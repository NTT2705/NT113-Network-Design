"""Generate staged HQ IOS text from context section 16. Never touches Packet Tracer.

Existing files are refused by default. Use --overwrite only after reviewing them.
"""
import argparse
from ipaddress import ip_interface, ip_network
from network_model import ROOT, DEVICES, L3, ACCESS, ZONES, LOOPBACKS, load_model, zone, interface, links_for

OUT = ROOT / "configs/hq"
NAMES = {10: "KINH_DOANH_A", 20: "TAI_CHINH_HC_A", 30: "VAN_HANH_B", 40: "IT_B",
         50: "QUAN_LY_NS_B", 60: "VOICE_A", 61: "VOICE_B", 70: "SERVER_A",
         80: "MANAGEMENT_A", 81: "MANAGEMENT_B"}


def phase(label, commands):
    return [f"! === {label} ===", "configure terminal", *commands, "end", "!"]


def render(device, m):
    core = device in DEVICES[:2]
    routed = links_for(m, device, "routed")
    trunks = links_for(m, device, "trunks")
    vlans = [] if core else [v for v in m["vlans"] if v["id"] in ZONES[zone(device)]]
    result = [f"! {device} - NT113 MOC 3B - OFFLINE, NOT PT VERIFIED",
              "! Read README.md. Start at privileged EXEC (#); run enable manually from >.",
              "! Paste ONE phase only. Complete that phase on ALL listed switches first.",
              "! No automatic save; verify each phase, then copy running-config startup-config.", "!"]
    result += phase("P0 HOSTNAME", [f"hostname {device}"])
    if routed:
        cmds = []
        for p, _, _, _, _ in routed:
            cmds += [f"interface {interface(p)}", " shutdown", " exit"]
        result += phase("P1A ISOLATE L3 - ALL SIX L3 SWITCHES BEFORE P1B", cmds)
        cmds = ["ip routing"]
        for p, peer, pp, ip, link in routed:
            cmds += [f"interface {interface(p)}", " shutdown", " no switchport",
                     f" description L3_to_{peer}_{pp}",
                     f" ip address {ip} {ip_network(link['subnet']).netmask}", " exit"]
        result += phase("P1B ROUTED PORTS - KEEP DOWN UNTIL ALL ENDS CONVERTED", cmds)
        cmds = []
        for p, _, _, _, _ in routed:
            cmds += [f"interface {interface(p)}", " no shutdown", " exit"]
        result += phase("P1C ENABLE L3 - ONLY AFTER P1B ON ALL SIX", cmds)
    if not core:
        cmds = []
        for v in vlans:
            cmds += [f"vlan {v['id']}", f" name {NAMES[v['id']]}", " exit"]
        for p, peer, pp, _, link in trunks:
            cmds += [f"interface {interface(p)}", " shutdown", f" description TRUNK_to_{peer}_{pp}"]
            if device in L3:
                cmds += [" switchport trunk encapsulation dot1q"]
            cmds += [" switchport mode trunk", " switchport trunk native vlan 1",
                     " switchport trunk allowed vlan " + ",".join(map(str, link["vlans"])), " exit"]
        result += phase("P2 VLAN AND TRUNKS - KEEP TRUNKS DOWN", cmds)
        cmds = ["spanning-tree mode rapid-pvst"]
        for v in vlans:
            priority = 32768 if device not in L3 else (24576 if v["active"] == device else 28672)
            cmds += [f"spanning-tree vlan {v['id']} priority {priority}"]
        result += phase("P3A STP - COMPLETE ON ALL FOUR DISTRIBUTION AND TWO ACCESS", cmds)
        cmds = []
        for p, _, _, _, _ in trunks:
            cmds += [f"interface {interface(p)}", " no shutdown", " exit"]
        result += phase("P3B ENABLE TRUNKS - ONLY AFTER P3A ON ALL SIX L2 SWITCHES", cmds)
        if device in L3:
            cmds = []
            for v in vlans:
                net = ip_network(v["subnet"])
                ip = net[2 if device.endswith("1") else 3]
                vid = v["id"]
                priority = 110 if v["active"] == device else 100
                cmds += [f"interface Vlan{vid}", f" description {NAMES[vid]}",
                         f" ip address {ip} {net.netmask}", f" standby {vid} ip {v['vip']}",
                         f" standby {vid} priority {priority}", f" standby {vid} preempt",
                         " no shutdown", " exit"]
            result += phase("P4 SVI AND HSRP - FOUR DISTRIBUTION SWITCHES", cmds)
    if device in L3:
        lb = LOOPBACKS[device]
        cmds = ["interface Loopback0", f" ip address {lb} 255.255.255.255", " exit",
                "router ospf 1", f" router-id {lb}", " passive-interface Loopback0"]
        # Explicit passive statements are the baseline compatibility alternative to passive default.
        # They precede ALL network statements, so no SVI is temporarily active in OSPF.
        cmds += [f" passive-interface Vlan{v['id']}" for v in vlans]
        cmds += [f" network {lb} 0.0.0.0 area 0"]
        for _, _, _, _, link in routed:
            net = ip_network(link["subnet"])
            cmds += [f" network {net.network_address} {net.hostmask} area 0"]
        for v in vlans:
            net = ip_network(v["subnet"])
            cmds += [f" network {net.network_address} {net.hostmask} area 0"]
        cmds += [" exit"]
        result += phase("P5 LOOPBACK AND OSPF AREA 0 - READ OPTIONAL P5B BEFORE ACCEPTANCE", cmds)
    else:
        result += ["! P4/P5: no routing, HSRP or management IP on this Access switch.",
                   f"! P6: confirmed endpoint mapping; paste {device}-P6.txt after prior phases.",
                   "! Fa0/1 and Fa0/2 MUST remain trunks. No PortFast/BPDU Guard here."]
    return "\n".join(result) + "\n"


def render_p6(device, m):
    commands = []
    for e in m["endpoints"]:
        if e["switch"] == device:
            commands += [f"interface {interface(e['port'])}",
                         f" description ENDPOINT_{e['name']}", " switchport mode access",
                         f" switchport access vlan {e['vlan']}", " no shutdown", " exit"]
    return "\n".join([
        f"! {device} - P6 ONLY - OFFLINE, NOT PT VERIFIED",
        "! Source: NT113_Moc_03B_Context_v2.md sections 16.3 and 23.",
        "! Start at privileged EXEC (#) after P0-P5/P5B checks. No IP changes on switches.",
        "! Fa0/1-2 remain trunks; optional PortFast/BPDU Guard: ADVANCED_OPTIONAL.md.",
        *phase(f"P6 CONFIRMED ENDPOINT PORTS ON {device}", commands),
    ]) + "\n"


def artifacts(m):
    files = {f"{d}.txt": render(d, m) for d in DEVICES}
    files.update({f"{d}-P6.txt": render_p6(d, m) for d in ACCESS})
    lines = ["# Bảng IP tĩnh endpoint — Mốc 3B", "",
             "Nguồn: NT113_Moc_03B_Context_v2.md mục 16.3 và 23. Bảy cổng đã xác minh qua ảnh image(20261202-082605).webp theo context; chưa kiểm thử IOS/ping.", "",
             "| Endpoint | Switch | Cổng đã xác minh | VLAN | IPv4 | Prefix | Subnet mask | Default gateway |",
             "|---|---|---|---:|---|---:|---|---|"]
    for e in m["endpoints"]:
        ip = ip_interface(e["address"])
        lines.append(f"| {e['name']} | {e['switch']} | {e['port']} | {e['vlan']} | {ip.ip} | /{ip.network.prefixlen} | {ip.netmask} | {e['gateway']} |")
    lines += ["", "Đầu xa của cả bảy endpoint: Fa0. Nhập ở Desktop > IP Configuration > Static sau khi paste P6 đúng Access switch.",
              "DNS để trống ở 3B; kiểm tra bằng địa chỉ IP. SRV-HQ chỉ dùng 10.10.16.10, chưa triển khai các dịch vụ khác.",
              "Chưa có endpoint Voice/Management; chưa cấu hình IP quản trị trên hai Access.",
              "Không gán .11–.14 của VLAN 70 cho server mới trong mốc này; đây là địa chỉ dịch vụ dự trữ trong thiết kế."]
    files["endpoint_ip.md"] = "\n".join(lines) + "\n"
    lines = ["# Bảng cổng CDP, endpoint và IP hạ tầng", "", "Nguồn: NT113_Moc_03B_Context_v2.md mục 16.1–16.3 và 23: 15 link CDP + 7 endpoint qua ảnh. Không phải kết quả thu thập mới do script thực hiện.", "",
             "## 9 liên kết routed", "", "| Đầu trái | Cổng | IP trái | Đầu phải | Cổng | IP phải | Subnet | Mask |",
             "|---|---|---|---|---|---|---|---|"]
    for l in m["routed"]:
        lines.append(f"| {l['left']} | {l['lp']} | {l['lip']} | {l['right']} | {l['rp']} | {l['rip']} | {l['subnet']} | 255.255.255.252 |")
    lines += ["", "## 6 trunk 802.1Q", "", "| Thiết bị | Cổng | Thiết bị | Cổng | VLAN allowed |", "|---|---|---|---|---|"]
    for l in m["trunks"]:
        lines.append(f"| {l['left']} | {l['lp']} | {l['right']} | {l['rp']} | {','.join(map(str,l['vlans']))} |")
    lines += ["", "Native VLAN 1 thống nhất hai đầu, không thêm VLAN 1 vào allowed list. Không mang VLAN người dùng qua Core.",
              "", "## SVI / HSRP / STP", "", "| VLAN | Subnet | Mask | VIP/group | SVI D1 | SVI D2 | HSRP Active / STP root ưu tiên |", "|---:|---|---|---|---|---|---|"]
    for v in m["vlans"]:
        net = ip_network(v["subnet"])
        lines.append(f"| {v['id']} | {net} | {net.netmask} | {v['vip']} / {v['id']} | {net[2]} | {net[3]} | {v['active']} |")
    lines += ["", "D1/D2 là DA1/DA2 cho khu A, DB1/DB2 cho khu B. HSRP priority 110/100; STP priority 24576/28672, Access 32768.",
              "", "## Loopback0 /32 và OSPF router ID", "", "| Switch | IP / Router ID | Số neighbor dự kiến |", "|---|---|---:|"]
    for d, ip in LOOPBACKS.items():
        lines.append(f"| {d} | {ip} | {len(links_for(m,d,'routed'))} |")
    lines += ["", "## 7 liên kết endpoint đã xác minh", "",
              "| Switch | Cổng | Endpoint | Cổng endpoint | VLAN |", "|---|---|---|---|---:|"]
    for e in m["endpoints"]:
        lines.append(f"| {e['switch']} | {e['port']} | {e['name']} | {e['remote_port']} | {e['vlan']} |")
    lines += ["", "Tổng 22 liên kết, 37 đầu cổng trên switch và 7 đầu cổng endpoint; không trùng cổng. P6 ở HQ-AA1-P6.txt / HQ-AB1-P6.txt; Fa0/1–2 trên Access giữ nguyên trunk."]
    files["port_map.md"] = "\n".join(lines) + "\n"
    lines = ["! RETIRED - endpoint mapping confirmed in context v2 sections 16.3 and 23.",
             "! This file is a pointer only; do not remove comment prefixes.",
             "! Paste HQ-AA1-P6.txt on HQ-AA1; paste HQ-AB1-P6.txt on HQ-AB1.",
             "! See README.md for prerequisite phases and endpoint_ip.md for static IP settings."]
    files["ENDPOINT_TEMPLATE.txt"] = "\n".join(lines) + "\n"
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    files = artifacts(load_model())
    # Updating endpoint artifacts must never silently alter existing P0-P5 commands.
    for d in DEVICES:
        path = OUT / f"{d}.txt"
        if path.exists():
            before = path.read_text(encoding="utf-8-sig").split("! P4/P5:", 1)[0]
            after = files[path.name].split("! P4/P5:", 1)[0]
            if before != after:
                parser.error(f"P0-P5 differs in {path.name}; review separately before regeneration")
    existing = [name for name in files if (OUT / name).exists()]
    if existing and not args.overwrite:
        parser.error("Refusing existing files: " + ", ".join(existing))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        path = OUT / name
        if path.exists() and path.read_text(encoding="utf-8-sig") == content:
            print(f"UNCHANGED {path.relative_to(ROOT)}")
            continue
        existed = path.exists()
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"{'UPDATED' if existed else 'CREATED'} {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
