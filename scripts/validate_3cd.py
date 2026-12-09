"""Offline validation of the proposed 3C/3D plan and rendered IOS artifacts.

Includes address/port checks, config semantics, static underlay route walking,
NAT ACL first-match checks, fault injection, and preservation of HQ/.pkt files.
None of these checks executes Packet Tracer or proves IOS feature support.
"""
import argparse
from collections import defaultdict
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import hashlib
from ipaddress import ip_address, ip_interface, ip_network
from itertools import combinations
import json
from pathlib import Path
import re
from network_model import load_model as load_hq
from network_model_3cd import ROOT, CONTEXT, PLAN, SERIAL_SLOTS, build_plan, load_plan, local_links
from generate_3cd import CROOT, DROOT, artifacts, merge_artifacts, split_phases


class Audit:
    def __init__(self): self.count=0; self.errors=[]
    def check(self, ok, message):
        self.count+=1
        if not ok: self.errors.append(message)


def parse(text):
    c=defaultdict(list); key='global'
    for line in text.splitlines():
        s=line.strip()
        if not s or s.startswith('!'): continue
        if s in ('configure terminal','end','exit'): key='global'; continue
        if s.startswith(('interface ','router ','vlan ','route-map ','ip access-list ')):
            key=s; c.setdefault(key,[])
        else: c[key].append(s)
    return c


def supported_ports(d):
    if d['model']=='PC-PT': return {'FastEthernet0'}
    if d['model']=='2911':
        return {f'GigabitEthernet0/{i}' for i in range(3)} | {f'Serial0/{slot}/{i}' for slot in d['hwic_2t_slots'] for i in range(2)}
    return {f'FastEthernet0/{i}' for i in range(1,25)} | {'GigabitEthernet0/1','GigabitEthernet0/2'}


def check_plan(p,a):
    expected=build_plan()
    a.check(p['source_sha256']==hashlib.sha256(CONTEXT.read_bytes()).hexdigest(),'Context changed since plan creation')
    a.check(p['asns']==expected['asns'],'ASNs differ from context')
    a.check(len(p['branches'])==3 and len(p['links'])==20,'Expected 3 branches and 20 new links')
    a.check(len(p['devices'])==20,'Expected 18 new devices + 2 existing Core references')
    a.check(sum(p['devices'][name]['hwic_2t_modules'] for name in SERIAL_SLOTS)==7,'Expected 7 HWIC-2T modules')
    for name,slots in SERIAL_SLOTS.items():
        dev=p['devices'][name]
        a.check(dev['model']=='2911' and dev['hwic_2t_slots']==slots and dev['hwic_2t_modules']==len(slots),f'{name}: actual slot inventory mismatch')
        a.check(dev['hardware_confirmed'] is True,f'{name}: hardware confirmation missing')
        a.check(dev['serial_inventory']==[f'Serial0/{s}/{i}' for s in slots for i in (0,1)],f'{name}: serial inventory mismatch')
    a.check(p['vpn_reserved']==expected['vpn_reserved'],'VPN subnet/cost reservations changed')
    a.check(p['lab_additions']==expected['lab_additions'],'Unexpected lab public additions')
    for b,ref in zip(p['branches'],expected['branches']):
        a.check(b==ref,f"BR{b['id']} IP/VLAN/loopback/endpoint plan differs from inherited proposal")
    known={l['id']:l for l in expected['links']}
    a.check(set(known)=={l['id'] for l in p['links']},'Unexpected topology adjacency')
    used=set(); leaves=[]; addresses={}
    def host(ip,n,who):
        x=ip_address(ip)
        a.check(x in n and (n.prefixlen==32 or x not in (n.network_address,n.broadcast_address)),f'Invalid host {ip}: {who}')
        a.check(x not in addresses,f'Duplicate IP {ip}: {who} / {addresses.get(x)}')
        addresses[x]=who
    hq=load_hq()
    for v in hq['vlans']:
        n=ip_network(v['subnet']); leaves.append(n)
        for i in (1,2,3): host(str(n[i]),n,f"HQ VLAN{v['id']} host{i}")
    for l in hq['routed']:
        n=ip_network(l['subnet']); leaves.append(n)
        host(l['lip'],n,l['left']); host(l['rip'],n,l['right'])
    for e in hq['endpoints']:
        x=ip_interface(e['address']); host(str(x.ip),x.network,e['name'])
    for i in range(1,8):
        n=ip_network(f'10.100.2.{i}/32');leaves.append(n);host(str(n[0]),n,f'HQ router ID {i}')
    for l in p['links']:
        ref=known[l['id']]
        for key in ('stage','kind','a','b','subnet','aip','bip','vlans','vlan','dce'):
            a.check(l.get(key)==ref.get(key),f"{l['id']}: inherited {key} changed")
        a.check(isinstance(l['confirmed'],bool),f"{l['id']}: confirmation must be boolean")
        for d,port in ((l['a'],l['ap']),(l['b'],l['bp'])):
            a.check(port in supported_ports(p['devices'][d]),f'{d}: unavailable proposed port {port}')
            a.check((d,port) not in used,f'Port reused: {d} {port}');used.add((d,port))
            if d in ('HQ-C1','HQ-C2'):
                a.check(port not in {f'FastEthernet0/{i}' for i in range(1,6)},f'{d}: existing HQ backbone port reused')
        if 'subnet' in l:
            n=ip_network(l['subnet'],strict=True);leaves.append(n)
            a.check(n.prefixlen==30,f"{l['id']}: not /30")
            host(l['aip'],n,l['a']);host(l['bip'],n,l['b'])
        if l['kind']=='wan':
            a.check(l['ap']==ref['ap'] and l['bp']==ref['bp'],f"{l['id']}: confirmed serial mapping mismatch")
            a.check(l.get('serial_ports_confirmed') is True,f"{l['id']}: serial inventory confirmation missing")
            a.check(l.get('dce_confirmed') is True and l['confirmed'] is True and l.get('dce_type')=='V.35',f"{l['id']}: user-confirmed cable/DCE V.35 status missing")
    for b in p['branches']:
        for v in b['vlans']:
            n=ip_network(v['subnet'],strict=True);leaves.append(n)
            a.check(n.subnet_of(ip_network(b['block'])),f"{b['cc']}: VLAN outside allocation")
            a.check(ip_address(v['gateway'])==n[1],f"{b['cc']}: gateway not first host")
            host(v['gateway'],n,f"{b['cc']} VLAN{v['id']}")
        for role in ('edge','cc'):
            n=ip_network(b[f'{role}_loopback']+'/32');leaves.append(n);host(str(n[0]),n,b[role])
        for e in b['endpoints']:
            x=ip_interface(e['address']);v=next(v for v in b['vlans'] if v['id']==e['vlan'])
            a.check(x.network==ip_network(v['subnet']) and e['gateway']==v['gateway'],f"{e['name']}: endpoint mask/gateway mismatch")
            host(str(x.ip),x.network,e['name'])
        a.check((b['access'],b['phone_reserved_port']) not in used,f"{b['access']}: phone reservation occupied")
    for k in ('ISP1_probe','ISP2_probe'):
        n=ip_network(p['lab_additions'][k]);leaves.append(n);host(str(n[0]),n,k)
    for b in p['vpn_reserved']:
        leaves += [ip_network(b['primary']),ip_network(b['secondary'])]
    leaves.append(ip_network('10.50.0.0/24'))
    for x,y in combinations(leaves,2): a.check(not x.overlaps(y),f'Leaf subnet overlap: {x}, {y}')
    for ip in ('10.10.16.11','10.10.16.12','10.10.16.13','10.10.16.14','10.10.17.10','10.10.18.10'):
        host(ip,ip_network(ip+'/24',strict=False),'HQ reserved')
    a.check(len(local_links(p,'HQ-E'))==4,'HQ Edge must have 4 independent routed links')
    a.check(len([x for x in used if x[0]=='ISP1' and x[1].startswith('Serial')])==4,'ISP1 needs 4 serial ports / two HWIC-2T modules')
    return len(leaves),len(addresses),len(used)


def read_configs(p):
    c={};d={}
    for b in p['branches']:
        for role in ('edge','cc','access'):
            name=b[role];c[name]=(ROOT/CROOT/'proposed'/f'{name}.txt').read_text(encoding='utf-8')
    for name in ('HQ-E','ISP1','ISP2'):
        d[name]=(ROOT/DROOT/'proposed'/f'{name}.txt').read_text(encoding='utf-8')
    for b in p['branches']:
        d[b['edge']]=(ROOT/DROOT/'proposed'/f"{b['edge']}-WAN.txt").read_text(encoding='utf-8')
        d[b['cc']]=(ROOT/DROOT/'proposed'/f"{b['cc']}-DEFAULT.txt").read_text(encoding='utf-8')
    for name in ('HQ-C1','HQ-C2'):
        d[name]=(ROOT/DROOT/'hq_future_additions'/f'{name}-ADDONLY.txt').read_text(encoding='utf-8')
    return c,d


def nat_permits(lines,src,dst):
    src,dst=ip_address(src),ip_address(dst)
    for row in lines:
        bits=row.split()
        if len(bits)<5 or bits[1]!='ip':continue
        snet=ip_network(f'{bits[2]}/{bits[3]}',strict=False)
        dnet=ip_network('0.0.0.0/0') if bits[4]=='any' else ip_network(f'{bits[4]}/{bits[5]}',strict=False)
        if src in snet and dst in dnet:return bits[0]=='permit'
    return False


def check_configs(p,c,d,a):
    for name,text in list(c.items())+list(d.items()):
        active=[s.strip() for s in text.splitlines() if s.strip() and not s.lstrip().startswith('!')]
        a.check(not any('<' in s or '>' in s for s in active),f'{name}: placeholder in commands')
        a.check('PROPOSED PORTS' in text or 'BASIC BGP MANUAL BACKUP' in text,
                f'{name}: deployment gating label missing')
        a.check(active.count('configure terminal')==active.count('end'),f'{name}: unbalanced phases')
        a.check(not any(s.startswith(('crypto ','interface Tunnel','telephony','ip dhcp','switchport voice','service-policy')) for s in active),f'{name}: 3E/3F feature in 3C/3D')
    for b in p['branches']:
        for role in ('edge','cc','access'):
            name=b[role];cfg=parse(c[name]);routed=[]
            ports={f'interface {x[1]}' for x in local_links(p,name,'3c')}
            if role!='access':ports.add('interface Loopback0')
            if role=='cc':ports|={f"interface Vlan{v['id']}" for v in b['vlans']}
            a.check({k for k in cfg if k.startswith('interface ')}==ports,f'{name}: wrong interface set')
            a.check(('ip routing' in cfg['global'])==(role=='cc'),f'{name}: ip routing role mismatch')
            a.check(not any(x.startswith(('ip route ','ip nat ')) for vals in cfg.values() for x in vals),f'{name}: WAN/default/NAT in 3C')
            a.check(not any(k.startswith('router bgp') for k in cfg),f'{name}: BGP in 3C')
            for l,port,ip,peer,pp,pip in local_links(p,name,'3c'):
                cmds=cfg['interface '+port]
                if l['kind']=='routed':
                    routed.append(l['subnet'])
                    a.check(f"ip address {ip} {ip_network(l['subnet']).netmask}" in cmds,f'{name}: routed IP mismatch')
                    if role=='cc':a.check('no switchport' in cmds,f'{name}: uplink not routed')
                if l['kind']=='trunk':
                    a.check('switchport mode trunk' in cmds and 'switchport trunk allowed vlan 10,20,60,80' in cmds,f'{name}: trunk VLAN mismatch')
                    a.check(not any('portfast' in x or 'bpduguard' in x for x in cmds),f'{name}: edge protections on trunk')
                if l['kind']=='endpoint':
                    a.check('switchport mode access' in cmds and f"switchport access vlan {l['vlan']}" in cmds,f'{name}: endpoint VLAN mismatch')
                a.check('no shutdown' in cmds,f'{name} {port}: administratively down')
            if role in ('cc','access'):
                a.check({k for k in cfg if k.startswith('vlan ')}=={f"vlan {v['id']}" for v in b['vlans']},f'{name}: wrong VLAN inventory')
                a.check('spanning-tree mode rapid-pvst' in cfg['global'],f'{name}: STP mode mismatch')
            if role=='cc':
                for v in b['vlans']:
                    a.check(f"ip address {v['gateway']} {ip_network(v['subnet']).netmask}" in cfg[f"interface Vlan{v['id']}"],f'{name}: SVI mismatch')
            if role!='access':
                o=cfg['router ospf 1'];lb=b[f'{role}_loopback']
                a.check(f'router-id {lb}' in o,f'{name}: OSPF RID mismatch')
                nets=[ip_network(x) for x in routed]+([ip_network(v['subnet']) for v in b['vlans']] if role=='cc' else [])
                want={f'network {n.network_address} {n.hostmask} area 0' for n in nets}|{f'network {lb} 0.0.0.0 area 0'}
                a.check({x for x in o if x.startswith('network ')}==want,f'{name}: OSPF area/network mismatch')
                wantpass={'passive-interface Loopback0'}|({f"passive-interface Vlan{v['id']}" for v in b['vlans']} if role=='cc' else set())
                a.check({x for x in o if x.startswith('passive-interface')}==wantpass,f'{name}: active OSPF on SVI')
    for name,text in d.items():
        cfg=parse(text)
        for l,port,ip,peer,pp,pip in local_links(p,name,'3d'):
            cmds=cfg['interface '+port]
            a.check(f"ip address {ip} {ip_network(l['subnet']).netmask}" in cmds,f'{name}: WAN IP/mask mismatch {port}')
            if l['kind']=='wan':
                a.check(('clock rate 64000' in cmds)==(l.get('dce')==name),f'{name}: wrong DCE clock assignment')
                a.check('encapsulation hdlc' in cmds,f'{name}: serial encapsulation mismatch')
        if name in ('HQ-C1','HQ-C2'):
            l,port,ip,peer,pp,pip=local_links(p,name,'3d')[0];n=ip_network(l['subnet'])
            a.check(set(cfg)=={'interface '+port,'router ospf 1'},f'{name}: delta touches unrelated HQ context')
            a.check(cfg['router ospf 1']==[f'no passive-interface {port}',f'network {n.network_address} {n.hostmask} area 0'],f'{name}: delta modifies existing OSPF')
        if name.startswith('ISP'):
            a.check(not any(k.startswith('router ospf') for k in cfg),f'{name}: enterprise OSPF on ISP')
            a.check(not any(x.startswith('ip route 10.') for x in cfg['global']),f'{name}: private route leaked to ISP')
            process=cfg[f"router bgp {p['asns'][name]}"]
            a.check([x for x in process if x.startswith('network ')]==['network 0.0.0.0 mask 0.0.0.0'],f'{name}: only explicit default may originate')
            hqpeer=next(e[5] for e in local_links(p,name,'3d') if e[3]=='HQ-E')
            a.check([x for x in process if x.startswith('neighbor ')]==[f'neighbor {hqpeer} remote-as 65000'],f'{name}: unexpected neighbor/export policy')
            a.check('ip route 0.0.0.0 0.0.0.0 Null0 254' in cfg['global'],f'{name}: lab default anchor missing')
    h=parse(d['HQ-E']);o=h['router ospf 1']
    expected={f"network {ip_network(e[0]['subnet']).network_address} 0.0.0.3 area 0" for e in local_links(p,'HQ-E','3d') if e[0]['kind']=='routed'}|{'network 10.100.2.7 0.0.0.0 area 0'}
    a.check({x for x in o if x.startswith('network ')}==expected,'HQ-E: OSPF must not include WAN')
    a.check('default-information originate' in o and not any('always' in x or x.startswith('redistribute') for x in o),'HQ-E: unconditional default/redistribution')
    a.check(not any(x.startswith('ip route 0.0.0.0') for x in h['global']),'HQ-E: static default bypasses BGP selection')
    bgp=h['router bgp 65000']
    a.check(not any(x.startswith(('network ','redistribute ')) for x in bgp),'HQ-E: private BGP export')
    a.check([x for x in bgp if x.startswith('neighbor ')]==['neighbor 192.0.2.1 remote-as 65001'],'HQ-E: must have ONLY primary active neighbor; transit risk')
    a.check('no neighbor 198.51.100.1 remote-as 65002' in bgp,'HQ-E: secondary peer not explicitly removed')
    for name,text in d.items():
        cmds=[x.strip() for x in text.splitlines() if x.strip() and not x.startswith('!')]
        a.check(not any(re.search(r'\b(prefix-list|route-map|local-preference|weight|distribute-list|default-originate)\b',x) for x in cmds),f'{name}: unsupported/unverified advanced BGP command')
        a.check(not any(x.startswith('redistribute ') for x in cmds),f'{name}: redistribution forbidden')
    for l,port,ip,peer,pp,pip in local_links(p,'HQ-E','3d'):
        if l['kind']=='routed':a.check('ip nat inside' in h['interface '+port],f'HQ-E: {port} not NAT inside');continue
        a.check('ip nat outside' in h['interface '+port],f'HQ-E: {port} not NAT outside')
    primary=next(e for e in local_links(p,'HQ-E','3d') if e[3]=='ISP1')
    a.check([x for x in h['global'] if x.startswith('ip nat inside source ')]==[f'ip nat inside source list NAT_HQ interface {primary[1]} overload'],'HQ-E: exactly one ISP1 PAT statement required')
    for name,source,acl in [('HQ-E','10.10.0.10','NAT_HQ')]+[(b['edge'],f"10.{b['x']}.0.10",'NAT_BRANCH') for b in p['branches']]:
        cfg=parse(d[name]);rules=cfg['ip access-list extended '+acl]
        for target in ('10.10.16.10','10.20.0.10','10.30.0.10','10.40.0.10','10.50.0.10','10.100.3.1','172.16.1.1','192.168.1.1'):
            a.check(not nat_permits(rules,source,target),f'{name}: NAT exemption fails for {target}')
        for target in ('198.18.1.1','198.18.2.1'):
            a.check(nat_permits(rules,source,target),f'{name}: external probe not PAT eligible')
        a.check(not nat_permits(rules,'192.168.99.10','198.18.1.1'),f'{name}: unexpected NAT source')
        a.check('ip route 10.0.0.0 255.0.0.0 Null0 254' in cfg['global'],f'{name}: private underlay discard missing')
    for b in p['branches']:
        cfg=parse(d[b['edge']]);l,port,ip,peer,pp,pip=local_links(p,b['edge'],'3d')[0]
        a.check(not any(x.startswith('router ospf') for x in cfg),'Branch WAN must not change private OSPF')
        a.check(f'ip route 0.0.0.0 0.0.0.0 {pip}' in cfg['global'],'Branch local ISP default missing')
        for target in ('192.0.2.2','198.51.100.2'):
            a.check(f'ip route {target} 255.255.255.255 {port} {pip}' in cfg['global'],f'{b["edge"]}: underlay peer route unpinned')
        core=parse(d[b['cc']]);edgeip=local_links(p,b['edge'],'3c')[0][2]
        a.check(dict(core)=={'global':[f'ip route 0.0.0.0 0.0.0.0 {edgeip}']},f'{b["cc"]}: local default delta mismatch')


def route_walk(p,d,start,target,primary_down=False):
    """Static public underlay model; insert ONLY the expected HQ BGP-selected default.

    This is a design check of next-hop reachability, not simulated OSPF/BGP convergence.
    """
    target=ip_address(target);current=start;seen=[]
    links=[l for l in p['links'] if l['stage']=='3d' and l['kind'] in ('wan','provider')]
    if primary_down:links=[l for l in links if l['id']!='HQ-E--ISP1']
    for _ in range(10):
        if current in seen:return False,seen+['LOOP']
        seen.append(current)
        cfg=parse(d[current]);adj=[];routes=[];own=[]
        for l in links:
            if l['a']==current:adj.append((l,l['aip'],l['bip'],l['b'],l['ap']))
            elif l['b']==current:adj.append((l,l['bip'],l['aip'],l['a'],l['bp']))
        for l,local,remote,peer,port in adj:
            own.append(ip_address(local));routes.append((ip_network(l['subnet']),0,remote,peer))
        if current.startswith('ISP'):own.append(ip_interface(p['lab_additions'][current+'_probe']).ip)
        if target in own:return True,seen
        for command in cfg['global']:
            if not command.startswith('ip route '):continue
            bits=command.split();n=ip_network(bits[2]+'/'+bits[3]);rest=bits[4:]
            if rest[0]=='Null0':routes.append((n,int(rest[1]) if len(rest)>1 else 1,None,'DROP'));continue
            hop=rest[0] if re.match(r'^\d+\.',rest[0]) else rest[1]
            match=next((x for x in adj if x[2]==hop),None)
            if match:routes.append((n,1,hop,match[3]))
        if current=='HQ-E':
            chosen='ISP2' if primary_down else 'ISP1'
            match=next((x for x in adj if x[3]==chosen),None)
            if match:routes.append((ip_network('0.0.0.0/0'),20,match[2],chosen))
        eligible=sorted([r for r in routes if target in r[0]],key=lambda r:(-r[0].prefixlen,r[1]))
        if not eligible or eligible[0][3]=='DROP':return False,seen+['DROP']
        current=eligible[0][3]
    return False,seen+['TTL']


def check_underlay(p,d,a):
    for b in p['branches']:
        wan=local_links(p,b['edge'],'3d')[0][2]
        for target in ('192.0.2.2','198.51.100.2'):
            ok,path=route_walk(p,d,b['edge'],target);a.check(ok,f'Proposed peer route broken: {path} -> {target}')
        for down in (False,True):
            ok,path=route_walk(p,d,'HQ-E',wan,down);a.check(ok,f'HQ return path broken primary_down={down}: {path}')
        ok,path=route_walk(p,d,b['edge'],'198.51.100.2',True);a.check(ok,f'Secondary peer unreachable in link-down model: {path}')
    for name in ['HQ-E']+[b['edge'] for b in p['branches']]:
        for target in ('198.18.1.1','198.18.2.1'):
            ok,path=route_walk(p,d,name,target);a.check(ok,f'Probe underlay broken: {path}')


def self_tests(p,c,d):
    results=[]
    for label,which,name,old,new in [
        ('trunk missing VLAN80','c','BR1-AS','allowed vlan 10,20,60,80','allowed vlan 10,20,60'),
        ('SVI active in OSPF','c','BR2-CC',' passive-interface Vlan20\n',''),
        ('wrong /25 mask','c','BR3-CC','10.40.1.1 255.255.255.128','10.40.1.1 255.255.255.0'),
        ('private BGP export','d','HQ-E','router bgp 65000','router bgp 65000\n network 10.10.0.0 mask 255.255.224.0'),
        ('NAT exemption removed','d','HQ-E',' deny ip 10.10.0.0 0.0.31.255 10.0.0.0 0.255.255.255\n',''),
        ('PAT wrong egress','d','HQ-E','ip nat inside source list NAT_HQ interface Serial0/3/0 overload','ip nat inside source list NAT_HQ interface Serial0/3/1 overload'),
        ('WAN OSPF leakage','d','HQ-E','router ospf 1','router ospf 1\n network 192.0.2.0 0.0.0.3 area 0'),
        ('unconditional OSPF default','d','HQ-E','default-information originate','default-information originate always'),
        ('HQ delta touches existing port','d','HQ-C1','interface GigabitEthernet0/2','interface FastEthernet0/1'),
        ('second HQ neighbor enables transit','d','HQ-E',' no neighbor 198.51.100.1 remote-as 65002',' neighbor 198.51.100.1 remote-as 65002'),
    ]:
        cc,dd=dict(c),dict(d);target=cc if which=='c' else dd
        if old not in target[name]:raise ValueError('Self-test fixture missing: '+label)
        target[name]=target[name].replace(old,new,1);a=Audit();check_configs(p,cc,dd,a)
        if not a.errors:raise ValueError('Self-test not detected: '+label)
        results.append('SELFTEST PASS: rejected '+label)
    mutated=deepcopy(p);mutated['links'][1]['ap']=mutated['links'][0]['ap']
    a=Audit();check_plan(mutated,a)
    if not a.errors:raise ValueError('Duplicate port not detected')
    results.append('SELFTEST PASS: rejected duplicate endpoint port')
    bad=dict(d);bad['ISP2']=bad['ISP2'].replace('ip route 203.0.113.0 255.255.255.252 198.18.0.1','ip route 203.0.113.0 255.255.255.252 198.18.0.99')
    a=Audit();check_underlay(p,bad,a)
    if not a.errors:raise ValueError('Broken provider next-hop not detected')
    results.append('SELFTEST PASS: rejected broken ISP2 return next-hop')
    bad=deepcopy(p); next(l for l in bad['links'] if l['id']=='BR1-E--ISP1')['ap']='Serial0/0/0'
    a=Audit();check_plan(bad,a)
    if not a.errors:raise ValueError('Stale serial slot not detected')
    results.append('SELFTEST PASS: rejected stale branch serial slot')
    return results


def command_scopes(text):
    """Independent ordered command/scope projection for CLI vs running-config."""
    result=[]; scope='global'
    for line in text.splitlines():
        s=line.strip()
        if s in ('!','exit','end','configure terminal'):
            scope='global'; continue
        if not s or s.startswith('!'): continue
        if not line[0].isspace():
            scope='global'; result.append((scope,s))
            if s.startswith(('interface ','router ','vlan ','route-map ','ip access-list ')): scope=s
        else: result.append((scope,s))
    return result


def check_merges(p,a):
    expected=merge_artifacts(p)
    for rel,text in expected.items():
        actual=(ROOT/rel).read_text(encoding='utf-8')
        a.check(actual==text,'Merge artifact stale/changed: '+str(rel))
    count=0
    for root in (CROOT/'merge',DROOT/'merge'):
        index=json.loads((ROOT/root/'index.json').read_text(encoding='utf-8'))
        a.check(len(index)==(9 if root.is_relative_to(CROOT) else 24),'Wrong Merge device/phase count: '+str(root))
        for row in index:
            count+=1; rel=root/row['file']; text=(ROOT/rel).read_text(encoding='utf-8')
            src=(ROOT/row['source']).read_text(encoding='utf-8')
            selected=[commands for label,commands in split_phases(src) if label.split()[0] in row['phases']]
            reference='\nend\nconfigure terminal\n'.join('\n'.join(commands) for commands in selected)
            a.check(command_scopes(text)==command_scopes(reference),'Merge loses/reorders commands or context: '+str(rel))
            commands=[s.strip() for s in text.splitlines() if s.strip() and not s.startswith('!')]
            a.check(commands.count('end')==1 and commands[-1]=='end','Merge end boundary invalid: '+str(rel))
            a.check(not any(s in ('configure terminal','exit','enable','write memory') or s.startswith(('copy ','show ','ping ')) for s in commands),
                    'EXEC wrapper/control command in Merge: '+str(rel))
            a.check(row['source_sha256']==hashlib.sha256((ROOT/row['source']).read_bytes()).hexdigest(),'Merge source hash mismatch: '+str(rel))
            if root.is_relative_to(DROOT):
                a.check(len(row['phases'])==1,'WAN phases must remain separate: '+str(rel))
                if 'HQ-C' in Path(row['source']).name:
                    a.check(Path(row['file']).parent.name=='hq_future_additions','HQ delta escaped isolated folder')
    for b in p['branches']:
        for role in ('cc','access'):
            rel=CROOT/'merge/vlan_cli'/f"{b[role]}-VLAN-CLI.txt"
            parsed=parse((ROOT/rel).read_text(encoding='utf-8'))
            a.check({k for k in parsed if k!='global'}=={f"vlan {v['id']}" for v in b['vlans']},'VLAN fallback scope changed: '+str(rel))
            for v in b['vlans']:
                a.check(parsed[f"vlan {v['id']}"]==[f"name BR_VLAN{v['id']}"],'VLAN fallback name mismatch')
    protected=json.loads((ROOT/'evidence/merge_cli_preservation.json').read_text(encoding='utf-8'))
    # Historical baseline is retained. 3D changes are explicitly authorized by
    # the serial-remap request and checked against the pre-edit command snapshot.
    protected={rel:digest for rel,digest in protected.items() if not Path(rel).is_relative_to(DROOT)}
    for rel,digest in protected.items():
        a.check(hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==digest,'Existing CLI/check file changed: '+rel)
    return count,len(protected)


def check_serial_revision(p,a):
    before=json.loads((ROOT/'evidence/3d_serial_remap_before.json').read_text(encoding='utf-8'))
    old=before['plan']; remap=defaultdict(dict)
    current={l['id']:l for l in p['links']}
    for l in old['links']:
        new=current[l['id']]
        if l['stage']=='3d' and l['kind']=='wan':
            for dk,pk in (('a','ap'),('b','bp')): remap[l[dk]][l[pk]]=new[pk]
            a.check({k:new[k] for k in l if k not in ('ap','bp','confirmed')}=={k:v for k,v in l.items() if k not in ('ap','bp','confirmed')},'Non-serial link property changed: '+l['id'])
        else: a.check({k:new[k] for k in l if k!='confirmed'}=={k:v for k,v in l.items() if k!='confirmed'},'Ethernet/LAN link changed: '+l['id'])
    for key in ('source','source_sha256','branches','lab_additions','asns','vpn_reserved','hq_edge_loopback'):
        a.check(p[key]==old[key],'Serial revision changed '+key)
    for name,dev in old['devices'].items():
        a.check(all(p['devices'][name][k]==v for k,v in dev.items()),'Original model/module/role changed: '+name)
    for rel,text in before['cli_3d'].items():
        now=(ROOT/rel).read_text(encoding='utf-8')
        if Path(rel).parent.name=='checks':
            a.check(now.startswith(text),'Original check commands changed: '+rel)
            continue
        device=next((name for name in remap if Path(rel).stem.startswith(name)),None)
        transformed=re.sub(r'Serial\d+/\d+/\d+',lambda m:remap[device].get(m[0],m[0]) if device else m[0],text)
        if Path(rel).stem in ('HQ-E','ISP1','ISP2'):
            old_d1=next(cmd for label,cmd in split_phases(transformed) if label.startswith('D1 '))
            new_d1=next(cmd for label,cmd in split_phases(now) if label.startswith('D1 '))
            a.check(old_d1==new_d1,'D1 changed: '+rel)
        else: a.check(command_scopes(now)==command_scopes(transformed),'Unrelated WAN command changed: '+rel)
    for rel,text in artifacts(p,'3d').items():
        a.check((ROOT/rel).read_text(encoding='utf-8')==text,'3D CLI/check/table stale: '+str(rel))
    recent=json.loads((ROOT/'evidence/3d_basic_bgp_before.json').read_text(encoding='utf-8'))
    for rel,digest in recent['protected'].items():
        a.check(hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==digest,'File modified during basic-BGP revision: '+rel)
    for rel,phases in recent['phases'].items():
        if 'D1' in phases:
            current_phases={label.split()[0]:cmd for label,cmd in split_phases((ROOT/rel).read_text(encoding='utf-8'))}
            a.check(current_phases['D1']==phases['D1'],'D1 commands differ from last deployment package: '+rel)
    for chosen,other in (('ISP1','ISP2'),('ISP2','ISP1')):
        c=next(e for e in local_links(p,'HQ-E','3d') if e[3]==chosen)
        o=next(e for e in local_links(p,'HQ-E','3d') if e[3]==other)
        bgp=parse((ROOT/DROOT/'manual_failover'/f'HQ-E-SELECT-{chosen}.txt').read_text(encoding='utf-8'))
        a.check(bgp['router bgp 65000']==[f"no neighbor {o[5]} remote-as {p['asns'][other]}",f"neighbor {c[5]} remote-as {p['asns'][chosen]}"],'Manual BGP break-before-make violation')
        pat=parse((ROOT/DROOT/'manual_failover'/f'HQ-E-PAT-{chosen}.txt').read_text(encoding='utf-8'))
        a.check(pat['global']==[f'no ip nat inside source list NAT_HQ interface {o[1]} overload',f'ip nat inside source list NAT_HQ interface {c[1]} overload'],'Manual PAT switch mismatch')
    for path in (ROOT/DROOT).rglob('*'):
        if path.is_file() and path.suffix in ('.txt','.md','.json'):
            a.check(not re.search(r'\b(?:Serial0/[01]/[01]|S0/[01]/[01]|serial\s+0/[01]/[01]|slots?[01]\b)',path.read_text(encoding='utf-8'),re.I),
                    'Obsolete Serial interface remains in 3D: '+str(path.relative_to(ROOT)))
    return len(recent['protected'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,default=PLAN)
    parser.add_argument('--report',type=Path,default=ROOT/'evidence/validate_3cd.txt')
    parser.add_argument('--self-test',action='store_true')
    args=parser.parse_args();a=Audit();out=['NT113 3C/3D OFFLINE STATIC VALIDATION',
        'Time ICT: '+datetime.now(timezone(timedelta(hours=7))).isoformat(timespec='seconds')]
    try:
        p=load_plan(args.plan);prefixes,ips,ports=check_plan(p,a);c,d=read_configs(p)
        check_configs(p,c,d,a);check_underlay(p,d,a)
        merge_count,cli_count=check_merges(p,a)
        revision_protected=check_serial_revision(p,a)
        fallback=(ROOT/DROOT/'compatibility/HQ-E-PAT-ISP1-ONLY.txt').read_text(encoding='utf-8')
        f=parse(fallback);primary=next(e for e in local_links(p,'HQ-E','3d') if e[3]=='ISP1')
        a.check('Not equivalent to dual-ISP' in fallback,'Fallback limitation label missing')
        a.check([x for x in f['global'] if x.startswith('ip nat inside source ')]==[
            f'ip nat inside source list NAT_HQ interface {primary[1]} overload'],'Single-ISP fallback translation mismatch')
        a.check(not any(k.startswith(('router ','route-map ')) for k in f),'Fallback changes routing or uses unsupported NAT route-map')
        config_error_count=len(a.errors)
        protected=json.loads((ROOT/'evidence/3cd_preservation.json').read_text(encoding='utf-8'))
        preservation_matches=0
        for rel,digest in protected.items():
            matches=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==digest
            preservation_matches+=matches
            a.check(matches,'Protected file differs from historical SHA256: '+rel)
        out += [f'CONFIG_RESULT: {"PASS" if not config_error_count else "FAIL"}; {config_error_count} errors before historical HQ preservation check',
                f'CHECKED: {prefixes} disjoint leaf prefixes including HQ and VPN reservations; {ips} unique allocated/reserved IP identities',
                f'CHECKED: 20 proposed links / {ports} unique new port ends; HQ Edge 4 independent L3 interfaces',
                'CHECKED: 9 branch configs from one template; 11 WAN/delta configs + 1 limited single-ISP PAT fallback',
                'CHECKED: VLAN/subnet/gateway, passive OSPF; default-only BGP origination; one active HQ neighbor (NO LP/filter support)',
                'CHECKED: NAT ACL exemptions, single ISP1 PAT, explicit manual BGP/PAT selection, private discard routes',
                'CHECKED: 23 static public underlay route walks; secondary path ASSUMES manual BGP selection, not automatic failover',
                f'CHECKED: {merge_count} Merge files preserve ordered commands/scopes; 6 VLAN CLI fallbacks; stage gates separated',
                f'CHECKED: {cli_count} historical 3C CLI/check files unchanged; D1 commands preserved; D2/D3 explicitly revised',
                f'CHECKED: {revision_protected} LAN/HQ/topology/baseline files unchanged during this revision; old Serial references absent from 3D',
                f'PRESERVATION: {preservation_matches}/{len(protected)} HQ/context/.pkt files match historical SHA256; baseline NOT rewritten',
                'SOURCE SHA256: '+hashlib.sha256(CONTEXT.read_bytes()).hexdigest(),
                'PLAN SHA256: '+hashlib.sha256(args.plan.read_bytes()).hexdigest()]
        if args.self_test:out+=self_tests(p,c,d)
    except (ValueError,KeyError,IndexError,TypeError,OSError) as e:a.errors.append(f'{type(e).__name__}: {e}')
    out += [f'RESULT: {"PASS" if not a.errors else "FAIL"}; {a.count} assertions; {len(a.errors)} errors']
    out += ['ERROR: '+e for e in a.errors]
    out += ['USER-REPORTED PASS: PT 8.2.2 / 2911 BR1-E C1/C2 Running Config Merge; hostname/IP/OSPF/passive Loopback0; self-ping 5/5.',
            'USER-REPORTED HARDWARE: six 2911 / seven HWIC-2T; ISP1 slots 2,3; other five routers slot 3.',
            'USER-REPORTED: WAN cabling complete; five ISP Serial ports DCE V.35; basic BGP remote-as accepted; prefix-list/route-map unsupported.',
            'PENDING: default network origination, PAT full command/runtime, manual peer switching, switch Merge; no automatic NAT/BGP failover claimed.',
            'PENDING: upstream reachability tracking and per-ISP front-door routing for simultaneous dual VPNs.',
            'NOT EXECUTED BY THIS VALIDATOR: Packet Tracer, IOS parser, real BGP/OSPF/NAT, ping or failover.',
            'HQ 49/49 final ICMP cases are inherited evidence from context section 27, not rerun here.']
    report='\n'.join(out)+'\n';print(report,end='')
    args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(report,encoding='utf-8')
    return bool(a.errors)


if __name__=='__main__':raise SystemExit(main())
