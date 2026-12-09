"""Separate 3C/3D extension; never modifies the working HQ model/configuration.

Run once to create planning/3cd_plan.json. Edit only proposed ports/status there
after actual topology verification, then run generate_3cd.py and validate_3cd.py.
"""
import hashlib
import json
from ipaddress import ip_network
from pathlib import Path
from network_model import rows, section

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = ROOT / 'context/NT113_Moc_03B_Context_P6.md'
PLAN = ROOT / 'planning/3cd_plan.json'
SERIAL_SLOTS = {'ISP1':[2,3], 'ISP2':[3], 'HQ-E':[3],
                'BR1-E':[3], 'BR2-E':[3], 'BR3-E':[3]}


def build_plan():
    source = CONTEXT.read_text(encoding='utf-8-sig')
    branch_rows = [r for r in rows(section(source, '### Chi nhánh', '## 4.')) if r[0].isdigit()]
    wan_rows = [r for r in rows(section(source, '## 6.', '## 7.')) if len(r) == 4 and '/' in r[1]]
    plan = dict(source=CONTEXT.relative_to(ROOT).as_posix(),
                source_sha256=hashlib.sha256(CONTEXT.read_bytes()).hexdigest(),
                status='PROPOSED_PORTS_NOT_VERIFIED', branches=[], devices={}, links=[],
                lab_additions={'isp_interconnect':'198.18.0.0/30',
                               'ISP1_probe':'198.18.1.1/32', 'ISP2_probe':'198.18.2.1/32'},
                capability_status={'3c_l3_stp_ospf':'pending', '3d_serial_modules':'pending',
                                   '3d_bgp_policy':'pending', '3d_nat_route_map':'pending'})
    def device(name, model, role, modules=0):
        plan['devices'][name] = dict(model=model, role=role, hwic_2t_modules=modules)
        if name in SERIAL_SLOTS:
            plan['devices'][name].update(hwic_2t_slots=SERIAL_SLOTS[name],hardware_confirmed=True,
                serial_inventory=[f'Serial0/{slot}/{port}' for slot in SERIAL_SLOTS[name] for port in (0,1)])
    def link(stage, kind, a, ap, b, bp, subnet=None, dce=None):
        item = dict(id=f'{a}--{b}', stage=stage, kind=kind, a=a, ap=ap, b=b, bp=bp, confirmed=False)
        if subnet:
            n=ip_network(subnet)
            item.update(subnet=str(n), aip=str(n[1]), bip=str(n[2]))
        if dce: item['dce']=dce
        if kind=='trunk': item['vlans']=[10,20,60,80]
        plan['links'].append(item)
        return item
    for i,x in enumerate((20,30,40),1):
        edge,cc,access=f'BR{i}-E',f'BR{i}-CC',f'BR{i}-AS'
        device(edge,'2911','branch_edge',1)
        device(cc,'3560-24PS','collapsed_core')
        device(access,'2960-24TT','access')
        b=dict(id=i, x=x, edge=edge, cc=cc, access=access, block=f'10.{x}.0.0/22',
               edge_loopback=f'10.100.2.{10*i+1}', cc_loopback=f'10.100.2.{10*i+2}',
               vlans=[], endpoints=[], phone_reserved_port='FastEthernet0/4')
        for r in branch_rows:
            b['vlans'].append(dict(id=int(r[0]), purpose=r[1], subnet=r[2].replace('x',str(x)),
                                   gateway=r[3].replace('x',str(x))))
        for vlan,p in ((10,'FastEthernet0/2'),(20,'FastEthernet0/3')):
            name=f'BR{i}-PC{vlan}'
            device(name,'PC-PT','endpoint')
            v=next(v for v in b['vlans'] if v['id']==vlan)
            net=ip_network(v['subnet'])
            b['endpoints'].append(dict(name=name,vlan=vlan,address=f'{net[10]}/{net.prefixlen}',gateway=v['gateway']))
            l=link('3c','endpoint',access,p,name,'FastEthernet0')
            l['vlan']=vlan
        link('3c','routed',edge,'GigabitEthernet0/0',cc,'GigabitEthernet0/1',f'10.100.1.{4*(i-1)}/30')
        link('3c','trunk',cc,'FastEthernet0/1',access,'FastEthernet0/1')
        plan['branches'].append(b)
    device('HQ-E','2911','hq_edge',1)
    device('ISP1','2911','isp',2)
    device('ISP2','2911','isp',1)
    for i in (1,2):
        device(f'HQ-C{i}','3560-24PS','existing_hq_core')
        link('3d','routed','HQ-E',f'GigabitEthernet0/{i-1}',f'HQ-C{i}','GigabitEthernet0/2',
             f'10.100.0.{36+4*(i-1)}/30')
    for i,r in enumerate(wan_rows[:2],1):
        # Source table: enterprise address is +2, ISP is +1.
        l=link('3d','wan','HQ-E',f'Serial0/3/{i-1}',f'ISP{i}',
               'Serial0/2/0' if i==1 else 'Serial0/3/0',r[1],f'ISP{i}')
        l.update(aip=r[2],bip=r[3])
    isp_ports=['Serial0/2/1','Serial0/3/0','Serial0/3/1']
    for b,r,port in zip(plan['branches'],wan_rows[2:],isp_ports):
        l=link('3d','wan',b['edge'],'Serial0/3/0','ISP1',port,r[1],'ISP1')
        l.update(aip=r[2],bip=r[3])
    link('3d','provider','ISP1','GigabitEthernet0/0','ISP2','GigabitEthernet0/0',plan['lab_additions']['isp_interconnect'])
    plan['hq_edge_loopback']='10.100.2.7'
    plan['asns']={'HQ-E':65000,'ISP1':65001,'ISP2':65002}
    plan['vpn_reserved']=[dict(branch=f'BR{i}',primary=f'10.100.3.{8*(i-1)}/30',
                               secondary=f'10.100.3.{8*(i-1)+4}/30',costs=[10,100]) for i in (1,2,3)]
    plan['status']='3D_SERIAL_HARDWARE_CONFIRMED_CABLING_PENDING'
    plan['capability_status']['3d_serial_modules']='confirmed_user_report_pt_8_2_2'
    for item in plan['links']:
        if item['kind']=='wan': item.update(serial_ports_confirmed=True,dce_confirmed=False)
    return plan


def load_plan(path=PLAN):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def local_links(p, name, stage=None):
    result=[]
    for l in p['links']:
        if stage and l['stage']!=stage: continue
        if l['a']==name: result.append((l,l['ap'],l.get('aip'),l['b'],l['bp'],l.get('bip')))
        elif l['b']==name: result.append((l,l['bp'],l.get('bip'),l['a'],l['ap'],l.get('aip')))
    return result


if __name__=='__main__':
    if PLAN.exists(): raise SystemExit('Plan already exists; review/edit it instead of overwriting confirmed ports.')
    PLAN.parent.mkdir(parents=True,exist_ok=True)
    PLAN.write_text(json.dumps(build_plan(),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'CREATED {PLAN.relative_to(ROOT)}; all 20 new links remain PROPOSED')
