# Triển khai nhanh 3C bằng Running Config Merge

## Bắt đầu Branch 1

**Router Merge đã được người dùng kiểm chứng trên PT 8.2.2 / Cisco 2911. Switch Merge chưa kiểm chứng.** Cấu hình BR1-E trong bộ này ghép C1/C2 đã thử, giữ nguyên lệnh. Không suy kết quả router sang VLAN/trunk/SVI/STP của switch, hoặc sang BGP/NAT của 3D. [Bằng chứng do người dùng báo](../../../../evidence/router_merge_poc_user_report.md).

Tên chuẩn trong model/CLI hiện hành là **BR1-AS (2960-24TT)**, tương ứng Access Switch mà yêu cầu gọi BR1-A1. Dùng tên BR1-AS để thống nhất; không có một thiết bị BR1-A1 bổ sung và không đổi hostname trong quy hoạch.

1. Dùng file thử/branch riêng đã Save As; không thử trên bản HQ đang hoạt động. Có thể tiếp tục file PoC đang có BR1-E đạt nếu đó là file riêng. Thêm **3560-24PS tên BR1-CC**, **2960-24TT tên BR1-AS**, hai **PC-PT**. Router 2911 chưa cần HWIC-2T cho 3C; lắp module theo kế hoạch khi chuẩn bị 3D.
2. Nối đúng bảng dưới, đối chiếu tên cổng thật trên model. Bảng vẫn là **đề xuất**, chưa có CDP/link evidence. Nếu khác cổng, sửa plan và sinh lại trước khi import.
3. Import [BR1-CC.txt](proposed/BR1-CC.txt) vào **BR1-CC**: Config > GLOBAL > Settings > **Running Config > Merge**. Chuyển CLI kiểm tra VLAN, trunk, routed port và SVI. Đây chính là file thử 3560, không cần một bản cấu hình riêng khác.
4. Import [BR1-AS.txt](proposed/BR1-AS.txt) vào **BR1-AS** cùng cách. Đây là file thử 2960. Kiểm tra VLAN/trunk/port access/STP như mục dưới. **Không dùng Startup Config Load** cho quy trình này.
5. BR1-E đã đạt PoC trên chính file thử hiện tại thì giữ nguyên; nếu router mới, import [BR1-E.txt](proposed/BR1-E.txt). Không cần import lại router đã đúng chỉ để thử cùng cấu hình.
6. Nhập IP PC theo bảng, chạy checklist. Chỉ sau khi cả hai switch đạt và LAN BR1 thông mới triển khai BR2, rồi BR3.
7. Khi đạt, trên từng thiết bị dùng `copy running-config startup-config`, chấp nhận tên đích mặc định; lưu file `.pkt` branch riêng. Các file Merge không tự lưu startup hoặc topology.

### Bảng nối dây Branch 1 (đề xuất)

| Thiết bị/cổng | Thiết bị/cổng bên kia | Dây | Vai trò |
|---|---|---|---|
| BR1-E G0/0 | BR1-CC Gi0/1 | Copper straight-through | Routed /30: 10.100.1.1 ↔ 10.100.1.2 |
| BR1-CC Fa0/1 | BR1-AS Fa0/1 | Copper cross-over | Trunk VLAN10,20,60,80; native VLAN1 |
| BR1-AS Fa0/2 | BR1-PC10 FastEthernet0 | Copper straight-through | VLAN10 |
| BR1-AS Fa0/3 | BR1-PC20 FastEthernet0 | Copper straight-through | VLAN20 |

Chừa BR1-AS Fa0/4 cho IP Phone, chưa triển khai thoại. [Bảng nối dây đủ ba branch](port_map.md) được sinh từ cùng plan.

### IP endpoint — Desktop > IP Configuration > Static

| PC | IP | Mask | Default gateway |
|---|---|---|---|
| BR1-PC10 | 10.20.0.10 | 255.255.255.0 | 10.20.0.1 |
| BR1-PC20 | 10.20.1.10 | 255.255.255.128 | 10.20.1.1 |

DNS để trống. Merge IOS không nhập IP cho PC. [Bảng sáu PC](../endpoint_ip.md) giữ nguyên.

## Kiểm tra switch Merge và VLAN database

Sau mỗi switch import, xem thông báo lỗi và chạy:

```text
show running-config
show vlan brief
show interfaces trunk
show spanning-tree vlan 10
show spanning-tree vlan 20
show spanning-tree vlan 60
show spanning-tree vlan 80
show ip interface brief
show cdp neighbors
```

Không dùng riêng `show running-config` để kết luận VLAN database đầy đủ. Phải thấy **VLAN10/20/60/80 active** trên cả CC/AS; AS Fa0/2 vào VLAN10, Fa0/3 vào VLAN20. Trunk Fa0/1 hai đầu phải forwarding các VLAN này, native VLAN1, encapsulation 802.1Q. STP rapid-pvst; CC priority cấu hình 24576, AS 32768 (giá trị Bridge ID hiển thị có thể cộng VLAN ID). Trong topology đơn này CC là root của bốn VLAN.

Nếu Merge bỏ qua VLAN hoặc STP báo VLAN chưa tồn tại, paste **file CLI bổ sung** tương ứng vào dấu `#`:

- [BR1-CC-VLAN-CLI.txt](vlan_cli/BR1-CC-VLAN-CLI.txt)
- [BR1-AS-VLAN-CLI.txt](vlan_cli/BR1-AS-VLAN-CLI.txt)

Mỗi file chỉ tạo/named VLAN10/20/60/80, không sửa IP/trunk/cổng. Sau đó Merge lại đúng file switch để áp lại các lệnh có thể bị bỏ qua do VLAN chưa tồn tại, rồi kiểm tra lại. Các file fallback cho BR2/BR3 cũng nằm trong `vlan_cli/`. Nếu vẫn lỗi, dùng phase C1/C2 của [CLI gốc](../proposed/) trên switch thử; gửi nguyên lỗi, không âm thầm bỏ routed port, STP hoặc OSPF.

Riêng BR1-CC cần xác nhận:

```text
show interfaces gigabitEthernet0/1 switchport
show ip protocols
show ip ospf
show ip ospf neighbor
show ip route
```

- `ip routing` được chấp nhận; Gi0/1 là routed port (`Switchport: Disabled`), IP 10.100.1.2/30.
- Trunk encapsulation được đặt trên 3560; file 2960 không có lệnh chọn encapsulation do dùng 802.1Q cố định.
- Loopback0 10.100.2.12/32; SVI Vlan10 10.20.0.1/24, Vlan20 10.20.1.1/25, Vlan60 10.20.2.1/24, Vlan80 10.20.1.129/26.
- OSPF process 1/router-id 10.100.2.12, các network Area0; Loopback0 và bốn SVI passive. Có **một neighbor FULL** với BR1-E khi link up, không có adjacency trên VLAN người dùng. BR1-E học bốn subnet VLAN qua OSPF.
- SVI có thể down khi VLAN chưa có cổng/trunk hoạt động; sau khi VLAN tồn tại và trunk forwarding cần kiểm tra lại. Không kết luận lỗi import chỉ từ SVI down khi chưa cắm dây.
- BR1-AS không có SVI quản trị, loopback hoặc OSPF trong thiết kế này; không thêm để làm đẹp kết quả.

Kiểm tra nhanh PC: mỗi PC ping gateway, PC còn lại và 10.100.2.11; trên BR1-E ping cả hai PC. Có thể retry sau ARP nhưng lưu cả timeout ban đầu. [Các file show/ping có sẵn](../checks/) và [checklist](../CHECKLIST.md) được giữ nguyên. Chưa cần WAN để thử LAN này.

## Bộ chín file

| Branch | Router | L3 switch | Access switch |
|---|---|---|---|
| BR1 | [BR1-E](proposed/BR1-E.txt) | [BR1-CC](proposed/BR1-CC.txt) | [BR1-AS](proposed/BR1-AS.txt) |
| BR2 | [BR2-E](proposed/BR2-E.txt) | [BR2-CC](proposed/BR2-CC.txt) | [BR2-AS](proposed/BR2-AS.txt) |
| BR3 | [BR3-E](proposed/BR3-E.txt) | [BR3-CC](proposed/BR3-CC.txt) | [BR3-AS](proposed/BR3-AS.txt) |

Mỗi file chứa đủ phase của thiết bị, không có wrapper EXEC; chỉ một `end` cuối. `exit` được đổi thành `!` như PoC router. Merge giữ cấu hình cũ không được đề cập: dùng thiết bị mới hoặc kiểm tra trạng thái trước; không coi Merge là replace/reset. Nguồn/SHA-256 nằm trong [index.json](index.json).

Sinh lại từ workspace, chỉ dùng Python chuẩn:

```powershell
python -B scripts/generate_3cd.py --stage 3c --format merge
python -B scripts/validate_3cd.py --report evidence/validate_3cd_merge.txt
```

Nếu đã sửa plan, sinh lại CLI bằng generator hiện có trước, rồi xuất Merge với `--overwrite` khi chủ động cập nhật file đã sinh. Export Merge từ chối CLI lệch model để tránh dùng IP/cổng cũ. Không chỉnh file HQ hoặc `.pkt` qua script. Không sử dụng GUI helper nữa.
