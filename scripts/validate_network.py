"""Offline ipaddress + staged IOS validation. Does NOT execute IOS or inspect .pkt.

Run: python scripts/validate_network.py --report evidence/validate_network.txt --self-test
Exit 0 = static checks passed (not Packet Tracer runtime validation); exit 1 = error.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import hashlib
from ipaddress import ip_address, ip_interface, ip_network
from itertools import combinations
from pathlib import Path
import platform
import re
from network_model import (ROOT, CONTEXT, DEVICES, L3, ACCESS, ZONES, LOOPBACKS,
                           load_model, rows, section, zone, interface, links_for)


class Audit:
    def __init__(self):
        self.errors = []
        self.count = 0

    def check(self, condition, message):
        self.count += 1
        if not condition:
            self.errors.append(message)


def validate_plan(m, audit):
    a = audit.check
    text = CONTEXT.read_text(encoding="utf-8-sig")
    blocks = [ip_network(r[1], strict=True) for r in rows(section(text, "## 3.", "### HQ"))
              if len(r) == 2 and r[1].startswith("10.")]
    a(len(blocks) == 6, "Expected six site/infrastructure allocation blocks")
    for x, y in combinations(blocks, 2):
        a(not x.overlaps(y), f"Aggregate overlap: {x} / {y}")
    leaves, addresses, used_ports = [], {}, set()

    def network(cidr, parent):
        net = ip_network(cidr, strict=True)
        a(net.subnet_of(ip_network(parent)), f"{net} outside {parent}")
        leaves.append(net)
        return net

    def host(value, net, identity):
        ip = ip_address(value)
        valid = ip in net and (net.prefixlen == 32 or ip not in (net.network_address, net.broadcast_address))
        a(valid, f"Invalid host {value} for {identity} in {net}")
        a(ip not in addresses, f"Duplicate IP {ip}: {addresses.get(ip)} / {identity}")
        addresses[ip] = identity

    a(len(m["routed"]) == 9 and len(m["trunks"]) == 6, "Expected 9 routed + 6 trunk links")
    counts = Counter()
    for kind in ("routed", "trunks"):
        for l in m[kind]:
            a(l["left"] != l["right"], "Self link found")
            for d, p in ((l["left"], l["lp"]), (l["right"], l["rp"])):
                a(d in DEVICES, f"Unknown device {d}")
                interface(p)  # validates physical range and canonical spelling
                a((d, p) not in used_ports, f"Port reused: {d} {p}")
                used_ports.add((d, p))
                counts[(d, kind)] += 1
            if kind == "routed":
                a(l["left"] in L3 and l["right"] in L3, "Routed link on Access")
                net = network(l["subnet"], "10.100.0.0/16")
                a(net.prefixlen == 30, f"Not /30: {net}")
                a(ip_address(l["lip"]) == net[1] and ip_address(l["rip"]) == net[2], f"Wrong left/right convention: {net}")
                host(l["lip"], net, f"{l['left']} {l['lp']}")
                host(l["rip"], net, f"{l['right']} {l['rp']}")
            else:
                a(l["left"] not in DEVICES[:2] and l["right"] not in DEVICES[:2], "Core on a trunk")
                a(zone(l["left"]) == zone(l["right"]), "Cross-zone L2 trunk")
                a(set(l["vlans"]) == set(ZONES[zone(l["left"])]), "Wrong trunk VLAN set")
                a(len(l["vlans"]) == len(set(l["vlans"])), "Duplicate VLAN in allowed list")
    a(len(used_ports) == 30, "Expected 30 unique switch-switch port ends")
    for d in DEVICES:
        a(counts[d, "routed"] == (5 if d in DEVICES[:2] else 2 if d in L3 else 0), f"Wrong L3 degree {d}")
        a(counts[d, "trunks"] == (0 if d in DEVICES[:2] else 2), f"Wrong trunk degree {d}")
    for d in ACCESS:
        a({x[0] for x in links_for(m, d, "trunks")} == {"Fa0/1", "Fa0/2"}, f"Access uplink mismatch {d}")
    vids = [v["id"] for v in m["vlans"]]
    a(len(vids) == len(set(vids)) == 10, "VLAN IDs not unique / not ten")
    a(set(vids) == set(ZONES["A"]) | set(ZONES["B"]), "Wrong HQ VLAN inventory")
    by_vlan = {}
    for v in m["vlans"]:
        a(1 <= v["id"] <= 4094, f"Invalid VLAN ID {v['id']}")
        net = network(v["subnet"], "10.10.0.0/19")
        by_vlan[v["id"]] = net
        a(ip_address(v["vip"]) == net[1], f"VIP must be first host VLAN {v['id']}")
        expected_pair = ("HQ-DA1", "HQ-DA2") if v["id"] in ZONES["A"] else ("HQ-DB1", "HQ-DB2")
        a(v["active"] in expected_pair, f"Wrong active/root zone VLAN {v['id']}")
        # VIP is ONE shared logical identity, intentionally repeated on two HSRP peers.
        host(v["vip"], net, f"HSRP VIP VLAN {v['id']}")
        for offset, d in enumerate(expected_pair, 2):
            host(str(net[offset]), net, f"{d} Vlan{v['id']}")
    for d, lb in LOOPBACKS.items():
        net = network(lb + "/32", "10.100.2.0/24")
        host(lb, net, f"{d} Loopback0 / router ID")
    a(len(m["endpoints"]) == 7, "Expected seven endpoints")
    a(len({e['name'] for e in m['endpoints']}) == 7, "Duplicate endpoint names")
    for e in m["endpoints"]:
        interface(e["port"])
        a(e["switch"] in ACCESS, f"Endpoint not on Access: {e['name']}")
        a(e["port"] not in ("Fa0/1", "Fa0/2"), f"Endpoint uses reserved uplink: {e['name']}")
        attachment = (e["switch"], e["port"])
        a(attachment not in used_ports, f"Endpoint port collision: {attachment}")
        used_ports.add(attachment)
        a(e["remote_port"] == "Fa0", f"Wrong endpoint NIC: {e['name']}")
        a(e["vlan"] in ZONES[zone(e["switch"])], f"Endpoint wrong zone {e['name']}")
        ip = ip_interface(e["address"])
        a(ip.network == by_vlan[e["vlan"]], f"Endpoint mask/subnet mismatch {e['name']}")
        a(ip_address(e["gateway"]) == ip.network[1], f"Endpoint gateway mismatch {e['name']}")
        host(str(ip.ip), ip.network, e["name"])
    a(len(used_ports) == 37, "Expected 37 unique switch ports across 22 links")
    a(len({(e['name'], e['remote_port']) for e in m['endpoints']}) == 7, "Duplicate endpoint NIC attachment")
    a(Counter(e['switch'] for e in m['endpoints']) == {'HQ-AA1': 4, 'HQ-AB1': 3}, "Wrong endpoint count per Access")
    for x, y in combinations(leaves, 2):
        a(not x.overlaps(y), f"HQ leaf subnet overlap: {x} / {y}")
    a(len(addresses) == 61, "Expected 61 unique HQ address identities")
    # These addresses are reserved/proposed, not configured by this deliverable.
    for value in ("10.10.16.11", "10.10.16.12", "10.10.16.13", "10.10.16.14", "10.10.17.10", "10.10.18.10"):
        host(value, ip_network(value + "/24", strict=False), "reserved/proposed " + value)
    return len(leaves), len(used_ports)


def parse_ios(text):
    contexts = defaultdict(list)
    current = "global"
    for raw in text.splitlines():
        cmd = raw.strip()
        if not cmd or cmd.startswith("!"):
            continue
        if cmd in ("configure terminal", "end", "exit"):
            current = "global"
        elif cmd.startswith(("interface ", "router ", "vlan ")):
            current = cmd
            contexts.setdefault(current, [])
        else:
            contexts[current].append(cmd)
    return contexts


def validate_configs(m, configs, audit):
    a = audit.check
    for d in DEVICES:
        text = configs[d]
        c = parse_ios(text)
        routed = links_for(m, d, "routed")
        trunks = links_for(m, d, "trunks")
        vlans = [] if d in DEVICES[:2] else [v for v in m['vlans'] if v['id'] in ZONES[zone(d)]]
        expected_interfaces = {f"interface {interface(x[0])}" for x in routed + trunks}
        if d in L3:
            expected_interfaces.add("interface Loopback0")
            expected_interfaces |= {f"interface Vlan{v['id']}" for v in vlans}
        a({k for k in c if k.startswith('interface ')} == expected_interfaces, f"{d}: unexpected/missing interface (including endpoint)")
        a({k for k in c if k.startswith('vlan ')} == {f"vlan {v['id']}" for v in vlans}, f"{d}: VLAN inventory mismatch")
        a(f"hostname {d}" in c['global'], f"{d}: hostname mismatch")
        a(('ip routing' in c['global']) == (d in L3), f"{d}: ip routing mismatch")
        a({k for k in c if k.startswith('router ')} == ({'router ospf 1'} if d in L3 else set()), f"{d}: routing process mismatch")
        stages = re.findall(r'^! === (P\w+) ', text, re.M)
        expected_stages = ['P0'] + (['P1A','P1B','P1C'] if d in L3 else [])
        if d not in DEVICES[:2]:
            expected_stages += ['P2','P3A','P3B'] + (['P4'] if d in L3 else [])
        if d in L3:
            expected_stages += ['P5']
        a(stages == expected_stages, f"{d}: phase sequence mismatch")
        for p, _, _, ip, l in routed:
            cmds = c[f"interface {interface(p)}"]
            net = ip_network(l['subnet'])
            a([x for x in cmds if x.startswith('ip address ')] == [f"ip address {ip} {net.netmask}"], f"{d} {p}: routed IP/mask mismatch")
            a('no switchport' in cmds and not any(x.startswith('switchport ') for x in cmds), f"{d} {p}: not exclusively routed")
            a([x for x in cmds if x in ('shutdown','no shutdown')] == ['shutdown','shutdown','no shutdown'], f"{d} {p}: unsafe activation order")
            a(cmds.index('shutdown') < cmds.index('no switchport') < cmds.index('no shutdown'), f"{d} {p}: routed conversion while active")
        for p, _, _, _, l in trunks:
            cmds = c[f"interface {interface(p)}"]
            allow = 'switchport trunk allowed vlan ' + ','.join(map(str,l['vlans']))
            a('switchport mode trunk' in cmds and allow in cmds, f"{d} {p}: trunk mode/allowed mismatch")
            a('switchport trunk native vlan 1' in cmds, f"{d} {p}: native VLAN mismatch")
            a(('switchport trunk encapsulation dot1q' in cmds) == (d in L3), f"{d} {p}: dot1q platform mismatch")
            a(not any(x.startswith(('ip address','switchport access','spanning-tree portfast','spanning-tree bpduguard','channel-group')) for x in cmds), f"{d} {p}: forbidden uplink command")
            a([x for x in cmds if x in ('shutdown','no shutdown')] == ['shutdown','no shutdown'], f"{d} {p}: trunk activation order")
        for v in vlans:
            vid = v['id']
            root_priority = 32768 if d not in L3 else 24576 if v['active'] == d else 28672
            a(f'spanning-tree vlan {vid} priority {root_priority}' in c['global'], f"{d} VLAN{vid}: STP root mismatch")
            if d in L3:
                net = ip_network(v['subnet'])
                cmds = c[f'interface Vlan{vid}']
                hsrp = {f"standby {vid} ip {v['vip']}", f"standby {vid} priority {110 if v['active'] == d else 100}", f"standby {vid} preempt"}
                a({x for x in cmds if x.startswith('standby ')} == hsrp, f"{d} VLAN{vid}: HSRP mismatch / tracking in baseline")
                a([x for x in cmds if x.startswith('ip address ')] == [f"ip address {net[2 if d.endswith('1') else 3]} {net.netmask}"], f"{d} VLAN{vid}: SVI IP/mask mismatch")
                a('no shutdown' in cmds, f"{d} VLAN{vid}: missing no shutdown")
        if vlans:
            a('spanning-tree mode rapid-pvst' in c['global'], f"{d}: Rapid PVST missing")
        if d in L3:
            lb = LOOPBACKS[d]
            a(c['interface Loopback0'] == [f'ip address {lb} 255.255.255.255'], f"{d}: loopback mismatch")
            ospf = c['router ospf 1']
            expected_passive = {'passive-interface Loopback0'} | {f"passive-interface Vlan{v['id']}" for v in vlans}
            a({x for x in ospf if 'passive-interface' in x} == expected_passive, f"{d}: passive interfaces mismatch")
            nets = [ip_network(x[4]['subnet']) for x in routed] + [ip_network(v['subnet']) for v in vlans]
            expected_networks = {f'network {n.network_address} {n.hostmask} area 0' for n in nets} | {f'network {lb} 0.0.0.0 area 0'}
            a({x for x in ospf if x.startswith('network ')} == expected_networks, f"{d}: OSPF networks/area mismatch")
            a(f'router-id {lb}' in ospf, f"{d}: OSPF router ID mismatch")
            if expected_passive and any(x.startswith('network ') for x in ospf):
                a(max(ospf.index(x) for x in expected_passive if x in ospf) < min(i for i,x in enumerate(ospf) if x.startswith('network ')), f"{d}: passive configured after network")
        commands = [x.strip() for x in text.splitlines() if x.strip() and not x.lstrip().startswith('!')]
        banned = ('router bgp','ip route ','default-information','redistribute','ip dhcp','ip helper-address',
                  'ip access-list','access-list','ip access-group','crypto','interface Tunnel','switchport voice',
                  'telephony','mls qos','service-policy','track ','ip sla','auto-cost',
                  'spanning-tree portfast default','spanning-tree portfast bpduguard default')
        a(not any(x.startswith(banned) for x in commands), f"{d}: out-of-scope/optional command in baseline")
        a(not any('<' in x or '>' in x for x in commands), f"{d}: placeholder/prompt in executable config")
        a(commands.count('configure terminal') == commands.count('end') == len(stages), f"{d}: unbalanced phase contexts")


def validate_p6(m, p6_configs, audit):
    """Check standalone P6 independently against confirmed context, not the generator."""
    a = audit.check
    for d in ACCESS:
        text = p6_configs[d]
        commands = [x.strip() for x in text.splitlines() if x.strip() and not x.lstrip().startswith('!')]
        c = parse_ios(text)
        endpoints = [e for e in m['endpoints'] if e['switch'] == d]
        expected_interfaces = {f"interface {interface(e['port'])}" for e in endpoints}
        a(set(c) == expected_interfaces, f'{d} P6: unexpected context / missing endpoint')
        headers = [x for x in commands if x.startswith('interface ')]
        a(len(headers) == len(set(headers)) == len(endpoints), f'{d} P6: duplicate/missing interface block')
        a(re.findall(r'^! === (P\w+) ', text, re.M) == ['P6'], f'{d} P6: phase mismatch')
        a(commands[0] == 'configure terminal' and commands[-1] == 'end', f'{d} P6: incorrect entry/exit')
        a(commands.count('configure terminal') == commands.count('end') == 1, f'{d} P6: unbalanced config block')
        a(commands.count('exit') == len(endpoints), f'{d} P6: missing interface exit')
        a(not any('<' in x or '>' in x for x in commands), f'{d} P6: unresolved placeholder/prompt')
        # Strict ordered command list also rejects routing/trunk/optional commands in P6.
        expected_commands = ['configure terminal']
        for e in endpoints:
            block = [f"description ENDPOINT_{e['name']}", 'switchport mode access',
                     f"switchport access vlan {e['vlan']}", 'no shutdown']
            a(c[f"interface {interface(e['port'])}"] == block, f"{d} {e['port']} P6: endpoint/VLAN/activation mismatch")
            expected_commands += [f"interface {interface(e['port'])}", *block, 'exit']
        expected_commands += ['end']
        a(commands == expected_commands, f'{d} P6: unexpected command or ordering')
        a(not any(x in headers for x in ('interface FastEthernet0/1', 'interface FastEthernet0/2')), f'{d} P6: trunk touched')


def self_test(m, configs, p6_configs):
    cases = [
        ('wrong routed mask', 'HQ-C1', 'ip address 10.100.0.5 255.255.255.252', 'ip address 10.100.0.5 255.255.255.0'),
        ('duplicate routed IP', 'HQ-C1', 'ip address 10.100.0.9 ', 'ip address 10.100.0.5 '),
        ('wrong trunk VLAN', 'HQ-AA1', 'allowed vlan 10,20,60,70,80', 'allowed vlan 10,20,30,60,70,80'),
        ('access mode on uplink', 'HQ-AA1', 'switchport mode trunk', 'switchport mode access'),
        ('active OSPF on SVI', 'HQ-DA1', ' passive-interface Vlan10\n', ''),
        ('HSRP/STP mismatch', 'HQ-DB2', 'standby 40 priority 110', 'standby 40 priority 100'),
        ('early L3 enable', 'HQ-C2', ' shutdown\n', ' no shutdown\n'),
        ('PortFast on trunk', 'HQ-AB1', ' switchport mode trunk', ' spanning-tree portfast\n switchport mode trunk'),
    ]
    output = []
    for label, d, old, new in cases:
        if old not in configs[d]:
            raise ValueError(f'Self-test fixture missing: {label}')
        mutated = dict(configs)
        mutated[d] = mutated[d].replace(old, new, 1)
        audit = Audit()
        validate_configs(m, mutated, audit)
        if not audit.errors:
            raise ValueError(f'Validator failed to reject: {label}')
        output.append('SELFTEST PASS: rejected ' + label)
    p6_cases = [
        ('P6 wrong endpoint VLAN', 'HQ-AA1', 'switchport access vlan 70', 'switchport access vlan 20'),
        ('P6 duplicate endpoint port', 'HQ-AA1', 'interface FastEthernet0/4', 'interface FastEthernet0/3'),
        ('P6 endpoint on trunk', 'HQ-AB1', 'interface FastEthernet0/3', 'interface FastEthernet0/1'),
        ('P6 swapped endpoint names', 'HQ-AA1', 'description ENDPOINT_PC-A-KD1', 'description ENDPOINT_PC-A-KD2'),
        ('P6 unresolved port', 'HQ-AB1', 'interface FastEthernet0/5', 'interface <UNKNOWN>'),
    ]
    for label, d, old, new in p6_cases:
        if old not in p6_configs[d]:
            raise ValueError(f'Self-test fixture missing: {label}')
        mutated = dict(p6_configs)
        mutated[d] = mutated[d].replace(old, new, 1)
        audit = Audit()
        validate_p6(m, mutated, audit)
        if not audit.errors:
            raise ValueError(f'Validator failed to reject: {label}')
        output.append('SELFTEST PASS: rejected ' + label)
    for label, index, port in [('model endpoint on trunk', 0, 'Fa0/1'),
                               ('model duplicate endpoint port', 1, 'Fa0/3')]:
        mutated = deepcopy(m)
        mutated['endpoints'][index]['port'] = port
        audit = Audit()
        validate_plan(mutated, audit)
        if not audit.errors:
            raise ValueError(f'Validator failed to reject: {label}')
        output.append('SELFTEST PASS: rejected ' + label)
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config-dir', type=Path, default=ROOT / 'configs/hq')
    p.add_argument('--report', type=Path)
    p.add_argument('--self-test', action='store_true')
    args = p.parse_args()
    audit = Audit()
    output = ['NT113 MOC 3B - OFFLINE VALIDATION ONLY',
              'Time: ' + datetime.now(timezone(timedelta(hours=7))).isoformat(timespec='seconds'),
              'Python: ' + platform.python_version(),
              'Source: context/NT113_Moc_03B_Context_v2.md sections 3, 5, 16, 23',
              'Context SHA256: ' + hashlib.sha256(CONTEXT.read_bytes()).hexdigest()]
    try:
        m = load_model()
        leaf_count, port_count = validate_plan(m, audit)
        configs = {d: (args.config_dir / (d + '.txt')).read_text(encoding='utf-8-sig') for d in DEVICES}
        validate_configs(m, configs, audit)
        p6_configs = {d: (args.config_dir / (d + '-P6.txt')).read_text(encoding='utf-8-sig') for d in ACCESS}
        validate_p6(m, p6_configs, audit)
        template = (args.config_dir / 'ENDPOINT_TEMPLATE.txt').read_text(encoding='utf-8-sig')
        audit.check(all(not line.strip() or line.lstrip().startswith('!') for line in template.splitlines()), 'Endpoint template contains executable lines')
        audit.check('RETIRED' in template and '<' not in template, 'Legacy endpoint template not retired')
        for d in ACCESS:
            audit.check(d + '-P6.txt' in template, f'Legacy template missing P6 pointer: {d}')
        output += [f'CHECKED: 6 non-overlapping site/infrastructure aggregate blocks; {leaf_count} HQ leaf prefixes',
                   'CHECKED: 10 VLAN subnets, 9 routed /30 links, 6 loopback /32 addresses',
                   f'CHECKED: 22 links (9 routed + 6 trunks + 7 endpoints); {port_count} unique switch ports + 7 endpoint NICs',
                   'CHECKED: 61 unique assigned address identities (HSRP VIP counted once per VLAN)',
                   'CHECKED: 4 reserved service IPs and 2 proposed Access management IPs have no collision',
                   'CHECKED: 7 confirmed endpoint ports match context v2; no port reuse or uplink collision',
                   'CHECKED: 8 IOS files, phase order, IP/mask, VLAN, trunk, STP, HSRP, passive OSPF, area 0',
                   'CHECKED: 2 executable P6 files match all 7 endpoint names/ports/VLANs; no placeholders',
                   'CHECKED: legacy endpoint template retired; Fa0/1-2 on Access remain untouched by P6']
        if args.self_test:
            output += self_test(m, configs, p6_configs)
        output += ['CONFIG SHA256:'] + [d + '.txt ' + hashlib.sha256(configs[d].encode('utf-8')).hexdigest() for d in DEVICES]
        output += [d + '-P6.txt ' + hashlib.sha256(p6_configs[d].encode('utf-8')).hexdigest() for d in ACCESS]
    except (ValueError, KeyError, IndexError, OSError) as exc:
        audit.errors.append(f'{type(exc).__name__}: {exc}')
    output += [f'RESULT: {"PASS" if not audit.errors else "FAIL"}; {audit.count} assertions; {len(audit.errors)} errors']
    output += ['ERROR: ' + e for e in audit.errors]
    output += ['PENDING: Packet Tracer application version, backup/startup-config verification, CLI feature support',
               'PENDING: optional 100000 Mbps OSPF reference bandwidth and multi-uplink HSRP tracking',
               'NOT TESTED: IOS parser, .pkt topology contents, ping, HSRP/STP/OSPF runtime or failover',
               'SCOPE: HQ 3B + aggregate block separation; future branch/WAN/VPN leaf plans are not audited here.']
    report = '\n'.join(output) + '\n'
    print(report, end='')
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding='utf-8', newline='\n')
    return 1 if audit.errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
