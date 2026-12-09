"""Generate separate proposed 3C and 3D packages from one branch template.

No writes to configs/hq, context, topology or existing 3B scripts.
"""
import argparse
import hashlib
import json
import re
from ipaddress import ip_interface, ip_network
from pathlib import Path
from network_model_3cd import ROOT, PLAN, load_plan, local_links

CROOT=Path('configs/branches/3c')
DROOT=Path('configs/wan/3d')


def block(label, commands):
    return [f'! === {label} ===','configure terminal',*commands,'end','!']


def header(name, stage):
    status='BASIC BGP MANUAL BACKUP - WAN CABLE/DCE CONFIRMED - PAT RUNTIME PENDING' if stage=='3d' else 'OFFLINE DRAFT - PROPOSED PORTS'
    return [f'! {name} - {stage.upper()} - {status}',
            '! DO NOT PASTE until model/module/ports match the confirmed topology.',
            '! Start at privileged EXEC (#). Paste one phase at a time; inspect errors.',
            '! No automatic save. No claim of Packet Tracer CLI support.', '!']


def physical(port, ip, subnet, peer, switched=False, dce=False):
    cmds=[f'interface {port}',' shutdown']
    if switched: cmds+=[' no switchport']
    cmds += [f' description TO_{peer}',f' ip address {ip} {ip_network(subnet).netmask}']
    if port.startswith('Serial'):
        cmds += [' encapsulation hdlc']
        if dce: cmds += [' clock rate 64000']
    return cmds+[' no shutdown',' exit']


def ospf(lb, nets, passive):
    cmds=['interface Loopback0',f' ip address {lb} 255.255.255.255',' exit',
          'router ospf 1',f' router-id {lb}',' passive-interface Loopback0']
    cmds += [f' passive-interface {port}' for port in passive]
    cmds += [f' network {lb} 0.0.0.0 area 0']
    for cidr in nets:
        n=ip_network(cidr)
        cmds += [f' network {n.network_address} {n.hostmask} area 0']
    return cmds+[' exit']


def branch_files(p,b):
    files={}
    for role in ('edge','cc','access'):
        name=b[role]
        lines=header(name,'3c')
        cmds=[f'hostname {name}']
        if role=='cc': cmds+=['ip routing']
        if role in ('cc','access'):
            cmds+=['spanning-tree mode rapid-pvst']
            for v in b['vlans']:
                cmds += [f"vlan {v['id']}", f" name BR_VLAN{v['id']}",' exit',
                         f"spanning-tree vlan {v['id']} priority {24576 if role=='cc' else 32768}"]
        routed_nets=[]
        for l,port,ip,peer,pp,pip in local_links(p,name,'3c'):
            if l['kind']=='routed':
                cmds+=physical(port,ip,l['subnet'],peer,role=='cc')
                routed_nets.append(l['subnet'])
            elif l['kind']=='trunk':
                cmds += [f'interface {port}',' shutdown',f' description TRUNK_TO_{peer}']
                if role=='cc': cmds+=[' switchport trunk encapsulation dot1q']
                cmds += [' switchport mode trunk',' switchport trunk native vlan 1',
                         ' switchport trunk allowed vlan 10,20,60,80',' no shutdown',' exit']
            elif l['kind']=='endpoint':
                cmds += [f'interface {port}',f' description ENDPOINT_{peer}',
                         ' switchport mode access',f" switchport access vlan {l['vlan']}",' no shutdown',' exit']
        lines+=block('C1 LOCAL LINKS VLAN STP - ALL THREE DEVICES OF THIS BRANCH',cmds)
        if role in ('edge','cc'):
            cmds=[]
            if role=='cc':
                for v in b['vlans']:
                    n=ip_network(v['subnet'])
                    cmds += [f"interface Vlan{v['id']}",f" ip address {v['gateway']} {n.netmask}",' no shutdown',' exit']
            cmds+=ospf(b[f'{role}_loopback'],routed_nets+([v['subnet'] for v in b['vlans']] if role=='cc' else []),
                       [f"Vlan{v['id']}" for v in b['vlans']] if role=='cc' else [])
            lines+=block('C2 SVI LOOPBACK OSPF AREA 0 - EDGE AND COLLAPSED CORE',cmds)
        lines += ['! C3: set PC static IPs from endpoint_ip.md, then run CHECKLIST.md.',
                  '! No WAN/NAT/default route/DHCP/voice services in 3C.']
        files[CROOT/'proposed'/f'{name}.txt']='\n'.join(lines)+'\n'
    return files


def private_discards():
    return ['ip route 10.0.0.0 255.0.0.0 Null0 254',
            'ip route 172.16.0.0 255.240.0.0 Null0 254',
            'ip route 192.168.0.0 255.255.0.0 Null0 254']


def nat_acl(name,source):
    n=ip_network(source)
    prefix=f'{n.network_address} {n.hostmask}'
    return [f'ip access-list extended {name}',
            f' deny ip {prefix} 10.0.0.0 0.255.255.255',
            f' deny ip {prefix} 172.16.0.0 0.15.255.255',
            f' deny ip {prefix} 192.168.0.0 0.0.255.255',
            f' permit ip {prefix} any',' exit']


def wan_files(p):
    files={}
    # The existing Core configs remain untouched; these deltas are offline-only.
    for i in (1,2):
        name=f'HQ-C{i}'
        l,port,ip,peer,pp,pip=local_links(p,name,'3d')[0]
        n=ip_network(l['subnet'])
        lines=header(name+' ADDONLY','3d')
        lines+=['! EXISTING HQ DEVICE: archive running-config and verify this port is unused.',
                '! Do not apply now. This future delta adds ONLY the new Edge link.']
        lines+=block('D1 FUTURE CORE ADDITION - ONLY AFTER APPROVED PORT CONFIRMATION',
                     physical(port,ip,l['subnet'],peer,True)+['router ospf 1',
                     f' no passive-interface {port}',f' network {n.network_address} {n.hostmask} area 0',' exit'])
        files[DROOT/'hq_future_additions'/f'{name}-ADDONLY.txt']='\n'.join(lines)+'\n'
    name='HQ-E'
    links=local_links(p,name,'3d')
    inside=[e for e in links if e[0]['kind']=='routed']
    outside=[e for e in links if e[0]['kind']=='wan']
    cmds=['hostname HQ-E']
    for l,port,ip,peer,pp,pip in links: cmds+=physical(port,ip,l['subnet'],peer)
    cmds+=ospf(p['hq_edge_loopback'],[e[0]['subnet'] for e in inside],[])+private_discards()
    lines=header(name,'3d')+block('D1 PORTS AND PRIVATE OSPF - NO DEFAULT YET',cmds)
    primary=next(e for e in outside if e[3]=='ISP1'); secondary=next(e for e in outside if e[3]=='ISP2')
    cmds=['router bgp 65000',f" bgp router-id {p['hq_edge_loopback']}",
          f" no neighbor {secondary[5]} remote-as {p['asns']['ISP2']}",
          f" neighbor {primary[5]} remote-as {p['asns']['ISP1']}",' exit']
    lines+=block('D2 BASIC EBGP - ONLY ISP1 NEIGHBOR ACTIVE - MANUAL BACKUP',cmds)
    cmds=nat_acl('NAT_HQ','10.10.0.0/19')
    for l,port,ip,peer,pp,pip in inside: cmds += [f'interface {port}',' ip nat inside',' exit']
    for l,port,ip,peer,pp,pip in outside:
        cmds += [f'interface {port}',' ip nat outside',' exit']
    cmds += [f'ip nat inside source list NAT_HQ interface {primary[1]} overload']
    lines+=block('D3 SINGLE ISP1 PAT - ACL INTERFACE OVERLOAD - RUNTIME UNVERIFIED',cmds)
    lines+=['! D4 gate: BGP/filter and public probes pass; D3 NAT syntax/roles accepted.',
            '! D4 provides LAN default routes; THEN test PC NAT before saving the checkpoint.',
            '! RIB-default conditional only; upstream reachability tracking is NOT implemented.']
    lines+=block('D4 ADVERTISE INSTALLED DEFAULT INTO OSPF',[
        'router ospf 1',' default-information originate',' exit'])
    files[DROOT/'proposed'/'HQ-E.txt']='\n'.join(lines)+'\n'
    for b in p['branches']:
        name=b['edge']
        l,port,ip,peer,pp,pip=local_links(p,name,'3d')[0]
        lan=local_links(p,name,'3c')[0]
        cmds=physical(port,ip,l['subnet'],peer)+[f'ip route 0.0.0.0 0.0.0.0 {pip}']+private_discards()
        # Pin both HQ public endpoints to the local ISP, never to a future VPN tunnel.
        for target in ('192.0.2.2','198.51.100.2'):
            cmds += [f'ip route {target} 255.255.255.255 {port} {pip}',
                     f'ip route {target} 255.255.255.255 Null0 254']
        lines=header(name+' WAN ADDONLY','3d')+block('D1 BRANCH WAN AND UNDERLAY - APPLY AFTER 3C',cmds)
        cmds=nat_acl('NAT_BRANCH',b['block'])+[
            f'interface {lan[1]}',' ip nat inside',' exit',f'interface {port}',' ip nat outside',' exit',
            f'ip nat inside source list NAT_BRANCH interface {port} overload']
        lines+=block('D3 BRANCH PAT - PRIVATE DESTINATIONS EXEMPT',cmds)
        files[DROOT/'proposed'/f'{name}-WAN.txt']='\n'.join(lines)+'\n'
        # A local static default on CC avoids exporting branch defaults into the future shared OSPF area.
        lines=header(b['cc']+' DEFAULT ADDONLY','3d')+block('D4 LOCAL DEFAULT - AFTER WAN UP AND PAT CONFIG ACCEPTED',[
            f'ip route 0.0.0.0 0.0.0.0 {lan[2]}'])
        files[DROOT/'proposed'/f"{b['cc']}-DEFAULT.txt"]='\n'.join(lines)+'\n'
    for name,other in (('ISP1','ISP2'),('ISP2','ISP1')):
        links=local_links(p,name,'3d')
        transit=next(e for e in links if e[0]['kind']=='provider')
        probe=ip_interface(p['lab_additions'][name+'_probe'])
        cmds=[f'hostname {name}']
        for l,port,ip,peer,pp,pip in links:
            cmds+=physical(port,ip,l['subnet'],peer,dce=l.get('dce')==name)
        cmds += ['interface Loopback100',f' ip address {probe.ip} 255.255.255.255',' exit']
        for l in p['links']:
            if l['kind']=='wan' and l['b']==other:
                n=ip_network(l['subnet'])
                cmds += [f'ip route {n.network_address} {n.netmask} {transit[5]}']
        otherprobe=ip_interface(p['lab_additions'][other+'_probe']).ip
        cmds += [f'ip route {otherprobe} 255.255.255.255 {transit[5]}']
        lines=header(name,'3d')+block('D1 PUBLIC UNDERLAY - DCE CLOCK MUST MATCH CABLE',cmds)
        hq=next(e for e in links if e[3]=='HQ-E')
        cmds=['ip route 0.0.0.0 0.0.0.0 Null0 254',
              f"router bgp {p['asns'][name]}",f' bgp router-id {probe.ip}',
              ' network 0.0.0.0 mask 0.0.0.0',f' neighbor {hq[5]} remote-as 65000',' exit']
        lines+=['! Provider default is intentionally originated for the simulated public lab only.',
                '! This is not evidence of real Internet connectivity or upstream failure detection.']
        lines+=block('D2 PROVIDER EBGP - DEFAULT ONLY',cmds)
        files[DROOT/'proposed'/f'{name}.txt']='\n'.join(lines)+'\n'
    for chosen,other in ((primary,secondary),(secondary,primary)):
        peer=chosen[3]
        cmds=['router bgp 65000',f" no neighbor {other[5]} remote-as {p['asns'][other[3]]}",
              f" neighbor {chosen[5]} remote-as {p['asns'][peer]}",' exit']
        files[DROOT/'manual_failover'/f'HQ-E-SELECT-{peer}.txt']='\n'.join(
            header('HQ-E MANUAL BGP SELECTION','3d')+block('D2SWITCH ONE ACTIVE NEIGHBOR - REMOVE OLD BEFORE ADDING NEW',cmds))+'\n'
        cmds=[f'no ip nat inside source list NAT_HQ interface {other[1]} overload',
              f'ip nat inside source list NAT_HQ interface {chosen[1]} overload']
        files[DROOT/'manual_failover'/f'HQ-E-PAT-{peer}.txt']='\n'.join(
            header('HQ-E MANUAL PAT SELECTION','3d')+['! Requires base D3; stop flows/clear translations before changing overload.']+
            block('D3SWITCH MANUAL PAT CHANGE - NOT AUTOMATIC FAILOVER',cmds))+'\n'
    return files


def tables(p,stage):
    root=CROOT if stage=='3c' else DROOT
    lines=[f'# Bảng nối dây {stage.upper()} — ĐỀ XUẤT, chưa xác nhận thực tế','',
           'Nguồn IP: context P6 mục 3/5/6; trạng thái mục 27. Mapping cổng và model là lựa chọn triển khai mới.',
           'Sửa cổng trong planning/3cd_plan.json rồi sinh lại; không nối dây dựa trên số cổng suy đoán.', '',
           '| Đầu A | Cổng A | IP A | Đầu B | Cổng B | IP B | Loại/subnet | Xác nhận |',
           '|---|---|---|---|---|---|---|---|']
    for l in p['links']:
        if l['stage']!=stage: continue
        label=l['kind']+' '+l.get('subnet','')
        if l['kind']=='trunk': label+=' VLAN10,20,60,80'
        if l['kind']=='endpoint': label+=f" VLAN{l['vlan']}"
        if 'dce' in l: label+=f" DCE={l['dce']}"
        lines.append(f"| {l['a']} | {l['ap']} | {l.get('aip','—')} | {l['b']} | {l['bp']} | {l.get('bip','—')} | {label} | {'Đã xác nhận' if l['confirmed'] else 'CHƯA'} |")
    lines += ['', '/30 dùng mask 255.255.255.252. Ethernet dùng Auto/copper phù hợp; serial dùng Serial DCE với phía ISP làm DCE, xác minh show controllers trước clock rate.',
              'Bảng là kế hoạch kết nối, không phải output CDP hoặc bằng chứng nối dây.']
    files={root/'port_map.md':'\n'.join(lines)+'\n'}
    if stage=='3d':
        text=files[root/'port_map.md']
        text=text.replace('ĐỀ XUẤT, chưa xác nhận thực tế','WAN ĐÃ NỐI; 5 CỔNG ISP DCE V.35 ĐÃ XÁC NHẬN; CORE LINK CHƯA XÁC NHẬN')
        text=text.replace('Mapping cổng và model là lựa chọn triển khai mới.',
                          '6 router 2911 / 7 HWIC-2T và inventory Serial đã được người dùng xác nhận từ ảnh PT 8.2.2; Ethernet giữ nguyên kế hoạch.')
        text=text.replace(' DCE=',' DCE V.35=')
        text+='\nNgười dùng xác nhận đã nối WAN và cả 5 cổng Serial ISP là DCE V.35; chưa có kết quả serial up/up hoặc BGP/PAT. Hai link Core vẫn giữ trạng thái riêng, không suy từ xác nhận WAN.\n'
        text+='ISP1: HWIC slots 2,3; ISP2/HQ-E/BR1-E/BR2-E/BR3-E: slot 3. Mỗi branch chỉ dùng Serial0/3/0, chừa Serial0/3/1.\n'
        files[root/'port_map.md']=text
    if stage=='3c':
        lines=['# Thiết bị và IP chi nhánh — đề xuất mô phỏng','',
               'Mỗi branch: 2911 + HWIC-2T (Edge), 3560-24PS (Collapsed Core), 2960-24TT (Access), 2 PC-PT. Tổng 15 thiết bị mới; không thay quy mô 200 người/5 Access mỗi chi nhánh trong thiết kế.', '',
               '| Branch | Edge / Loopback0 | Collapsed Core / Loopback0 | Access | Khối IP |',
               '|---|---|---|---|---|']
        for b in p['branches']:
            lines.append(f"| BR{b['id']} | {b['edge']} / {b['edge_loopback']}/32 | {b['cc']} / {b['cc_loopback']}/32 | {b['access']} | {b['block']} |")
        lines+=['','| Branch | VLAN | Subnet | Mask | Gateway SVI |','|---|---:|---|---|---|']
        for b in p['branches']:
            for v in b['vlans']:
                lines.append(f"| BR{b['id']} | {v['id']} | {v['subnet']} | {ip_network(v['subnet']).netmask} | {v['gateway']} |")
        lines+=['','Gateway là SVI trên một Collapsed Core; không HSRP. Access không có IP quản trị trong bộ này.',
                'Chừa Fa0/4 trên mỗi Access cho IP Phone: chưa cấu hình/shutdown cổng này. 2960-24TT không cấp PoE; thêm adapter cho điện thoại hoặc chọn Access PoE phù hợp sau khi xác minh. VLAN60 đã có, chưa có thoại/DHCP/option150.']
        files[root/'devices_ip.md']='\n'.join(lines)+'\n'
        lines=['# IP tĩnh 6 PC đại diện — địa chỉ .10 là đề xuất mới','',
               '| PC | Switch/cổng đề xuất | VLAN | IP | Mask | Gateway |','|---|---|---:|---|---|---|']
        for b in p['branches']:
            for e in b['endpoints']:
                l=next(l for l in p['links'] if l['b']==e['name'])
                ip=ip_interface(e['address'])
                lines.append(f"| {e['name']} | {l['a']} {l['ap']} | {e['vlan']} | {ip.ip} | {ip.netmask} | {e['gateway']} |")
        lines+=['','Nhập Desktop > IP Configuration > Static, DNS trống. CLI switch không tự cấp IP cho PC. Không dùng DHCP ở 3C.']
        files[root/'endpoint_ip.md']='\n'.join(lines)+'\n'
    return files


def artifacts(p,stage='all'):
    result={}
    if stage in ('3c','all'):
        for b in p['branches']: result.update(branch_files(p,b))
        result.update(tables(p,'3c'))
        for b in p['branches']:
            for role in ('edge','cc','access'):
                name=b[role]
                show=['show cdp neighbors','show ip interface brief']
                if role!='edge': show+=['show vlan brief','show interfaces trunk','show spanning-tree']
                if role!='access':show+=['show ip ospf neighbor','show ip protocols','show ip ospf','show ip route']
                if role=='edge':show += ['ping '+str(ip_interface(e['address']).ip) for e in b['endpoints']]
                result[CROOT/'checks'/f'{name}-SHOW.txt']='\n'.join(show)+'\n'
            for e in b['endpoints']:
                other=next(x for x in b['endpoints'] if x['name']!=e['name'])
                result[CROOT/'checks'/f"{e['name']}-PING.txt"]='\n'.join([
                    'ping '+e['gateway'],'ping '+str(ip_interface(other['address']).ip),'ping '+b['edge_loopback']])+'\n'
    if stage in ('3d','all'):
        result.update(wan_files(p))
        result.update(tables(p,'3d'))
        links=local_links(p,'HQ-E','3d')
        primary=next(e for e in links if e[3]=='ISP1')
        cmds=nat_acl('NAT_HQ','10.10.0.0/19')
        for l,port,ip,peer,pp,pip in links:
            cmds += [f'interface {port}', ' ip nat inside' if l['kind']=='routed' else ' ip nat outside',' exit']
        cmds += [f'ip nat inside source list NAT_HQ interface {primary[1]} overload']
        result[DROOT/'compatibility'/'HQ-E-PAT-ISP1-ONLY.txt']='\n'.join([
            *header('HQ-E SINGLE ISP PAT ONLY','3d'),
            '! LIMITED COMPATIBILITY TEST. Not equivalent to dual-ISP NAT/failover.',
            '! Same single-ISP1 PAT policy as current HQ-E D3; choose ONE entry point, not both.',
            '! Do not apply while using ISP2 or after unknown prior NAT configuration.',
            *block('D3COMPAT SINGLE ISP1 PAT - DOES NOT SATISFY DUAL ISP NAT',cmds)])+'\n'
        for name in ['HQ-E','ISP1','ISP2']+[b['edge'] for b in p['branches']]:
            commands=['show ip interface brief','show ip route']
            if name in ('HQ-E','ISP1','ISP2'):commands+=['show ip bgp summary','show ip bgp']
            if not name.startswith('ISP'):commands+=['show ip nat translations','show ip nat statistics','show access-lists']
            if name=='HQ-E':commands+=['show ip ospf neighbor','show ip protocols']
            for l,port,ip,peer,pp,pip in local_links(p,name,'3d'):
                if port.startswith('Serial'):
                    commands += ['show controllers '+port.replace('Serial','serial '),
                                 'show interfaces '+port,'ping '+pip]
            result[DROOT/'checks'/f'{name}-SHOW.txt']='\n'.join(commands)+'\n'
    return result


def split_phases(text):
    """Extract the existing staged CLI without changing configuration commands."""
    phases=[]; label=None; commands=None
    for line in text.splitlines():
        if line.startswith('! === '): label=line[6:].removesuffix(' ===')
        elif line=='configure terminal':
            if not label or commands is not None: raise ValueError('Invalid phase opening')
            commands=[]
        elif line=='end':
            if commands is None: raise ValueError('Unexpected end')
            phases.append((label,commands)); commands=None; label=None
        elif line.strip() and not line.startswith('!'):
            if commands is None: raise ValueError('Command outside configuration phase: '+line)
            commands.append(line)
    if commands is not None or not phases: raise ValueError('Incomplete configuration phases')
    return phases


def render_merge(phases, source, gate):
    lines=['! RUNNING CONFIG MERGE - no EXEC wrappers',f'! Source: {source.as_posix()}',
           ('! WAN cable/DCE confirmed; basic BGP profile; PAT overload runtime unverified.' if source.is_relative_to(DROOT)
            else '! Proposed ports: verify actual model/ports before import.'),f'! Gate: {gate}',
           '! Merge adds commands; it does not reset an existing device. No automatic save.','!']
    for label,commands in phases:
        lines += ['! === '+label+' ===']
        lines += ['!' if line.strip()=='exit' else line for line in commands]
        lines += ['!']
    return '\n'.join(lines+['end'])+'\n'


def merge_artifacts(p, stage='all'):
    """Convert existing CLI files only; fail if they drift from the current model."""
    result={}; entries={'3c':[],'3d':[]}
    for source, expected in artifacts(p,stage).items():
        if source.suffix!='.txt' or source.parent.name not in ('proposed','hq_future_additions','compatibility','manual_failover'): continue
        if not (ROOT/source).exists(): raise ValueError('Generate CLI first: '+str(source))
        text=(ROOT/source).read_text(encoding='utf-8')
        if text!=expected: raise ValueError('CLI differs from current model; reconcile before Merge export: '+str(source))
        phases=split_phases(text)
        is_branch=source.is_relative_to(CROOT); key='3c' if is_branch else '3d'
        root=(CROOT if is_branch else DROOT)/'merge'
        if is_branch:
            role=next(role for b in p['branches'] for role in ('edge','cc','access') if b[role]==source.stem)
            gate=('2911 C1/C2 Merge verified by user on BR1-E only; other devices pending' if role=='edge'
                  else 'SWITCH MERGE UNVERIFIED: verify VLAN database, trunk, STP and L3 functions as applicable')
            groups=[(root/'proposed'/source.name,phases,gate)]
            if role!='edge':
                vlan_commands=[]; active=False
                for line in phases[0][1]:
                    if re.fullmatch(r'vlan \d+',line): active=True
                    if active: vlan_commands.append(line)
                    if active and line.strip()=='exit': active=False
                if active or not vlan_commands: raise ValueError('Invalid VLAN fallback')
                rel=root/'vlan_cli'/f'{source.stem}-VLAN-CLI.txt'
                result[rel]='\n'.join(['! CLI ONLY - privileged EXEC #; use if Merge omitted VLAN database.',
                                       'configure terminal',*vlan_commands,'end'])+'\n'
        else:
            groups=[]
            for phase in phases:
                code=phase[0].split()[0]
                if source.parent.name=='hq_future_additions':
                    folder='hq_future_additions'; gate='OFFLINE HQ DELTA ONLY; unused-port confirmation and separate deployment authorization required'
                elif source.parent.name=='compatibility':
                    folder='compatibility'; gate='SINGLE ISP1 PAT alternate entry point; same policy as HQ D3; not dual-ISP acceptance'
                elif source.parent.name=='manual_failover':
                    folder='manual_failover'; gate='MANUAL SWITCH ONLY after initial phases; BGP and PAT are separate actions; no automatic failover'
                elif code=='D1':
                    folder='module_gated'; gate='WAN inventory/cabling/ISP DCE confirmed; validate serial up/up after import; HQ Core integration separate'
                elif code in ('D2','D3'):
                    folder='capability_gated'; gate='Basic BGP only; network-default and complete ACL/PAT overload need runtime validation; one active HQ neighbor'
                elif code=='D4':
                    folder='routing_gated'; gate='Only after WAN/BGP/public probes and D3 PAT syntax/roles accepted; then test PC NAT'
                else: raise ValueError('Unknown WAN phase '+code)
                groups.append((root/folder/f'{source.stem}-{code}.txt',[phase],gate))
        for rel, selected, gate in groups:
            result[rel]=render_merge(selected,source,gate)
            entries[key].append({'file':rel.relative_to(root).as_posix(),'source':source.as_posix(),
                                 'source_sha256':hashlib.sha256((ROOT/source).read_bytes()).hexdigest(),
                                 'phases':[x[0].split()[0] for x in selected],'gate':gate})
    for key,rows in entries.items():
        if not rows: continue
        root=(CROOT if key=='3c' else DROOT)/'merge'
        result[root/'index.json']=json.dumps(rows,ensure_ascii=False,indent=2)+'\n'
        result[root/'port_map.md']=tables(p,key)[(CROOT if key=='3c' else DROOT)/'port_map.md']
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,default=PLAN)
    parser.add_argument('--stage',choices=['3c','3d','all'],default='all')
    parser.add_argument('--overwrite',action='store_true')
    parser.add_argument('--format',choices=['cli','merge'],default='cli',
                        help='Merge export reads existing CLI; default preserves previous behavior')
    parser.add_argument('--require-confirmed',action='store_true')
    args=parser.parse_args()
    p=load_plan(args.plan)
    if args.require_confirmed:
        pending=[l['id'] for l in p['links'] if (args.stage=='all' or l['stage']==args.stage) and not l['confirmed']]
        if pending: parser.error('Ports remain unconfirmed: '+', '.join(pending))
    files=artifacts(p,args.stage) if args.format=='cli' else merge_artifacts(p,args.stage)
    changed=[str(path) for path,data in files.items() if (ROOT/path).exists() and (ROOT/path).read_text(encoding='utf-8')!=data]
    if changed and not args.overwrite: parser.error('Refusing to overwrite changed files: '+', '.join(changed))
    for rel,data in files.items():
        path=ROOT/rel
        if not str(rel).startswith(('configs\\branches\\3c','configs\\wan\\3d','configs/branches/3c','configs/wan/3d')):
            raise ValueError('Unsafe output path')
        if path.exists() and path.read_text(encoding='utf-8')==data: continue
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(data,encoding='utf-8',newline='\n')
    print(f'Prepared {len(files)} artifacts; stage={args.stage}; format={args.format}; ports are proposals until evidence confirms them.')


if __name__=='__main__': main()
