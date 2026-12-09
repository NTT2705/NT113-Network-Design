# NT113 — Bộ chuẩn bị Mốc 3B: LAN HQ

**Trạng thái: đã chuẩn bị offline, gồm P6 với đủ bảy cổng endpoint đã xác minh; chưa có kết quả chạy Packet Tracer.** Nguồn hiện hành: [context v2](../../context/NT113_Moc_03B_Context_v2.md), đặc biệt mục 16.3 và 23. Mục 23 thay thế các điều kiện chờ endpoint trong phần lịch sử. Giữ nguyên nội dung cấu hình P0–P5; hai file Access chỉ đổi comment cuối để trỏ tới P6 riêng.

## 1. File và phạm vi

| File | Sử dụng |
|---|---|
| HQ-C1.txt, HQ-C2.txt | Hai Core L3, chỉ routed port/loopback/OSPF |
| HQ-DA1.txt, HQ-DA2.txt | Distribution khu A |
| HQ-DB1.txt, HQ-DB2.txt | Distribution khu B |
| HQ-AA1.txt, HQ-AB1.txt | Access: VLAN, trunk, STP; giữ nguyên các pha trước P6 |
| [HQ-AA1-P6.txt](HQ-AA1-P6.txt), [HQ-AB1-P6.txt](HQ-AB1-P6.txt) | Hai khối P6 hoàn chỉnh, chỉ cấu hình bảy access port đã xác minh |
| [port_map.md](port_map.md) | 15 link CDP + 7 endpoint, IP /30, SVI/VIP, loopback và vai trò |
| [endpoint_ip.md](endpoint_ip.md) | IP tĩnh, mask, gateway của 6 PC và SRV-HQ |
| [ENDPOINT_TEMPLATE.txt](ENDPOINT_TEMPLATE.txt) | Template cũ đã ngừng dùng; chỉ còn comment trỏ tới hai file P6 |
| [ADVANCED_OPTIONAL.md](ADVANCED_OPTIONAL.md) | Lệnh cần kiểm tra hỗ trợ riêng, xử lý khác biệt với thiết kế |
| [validate_network.py](../../scripts/validate_network.py) | Kiểm tra tĩnh bằng thư viện chuẩn Python `ipaddress` |
| [network_model.py](../../scripts/network_model.py) | Đọc trực tiếp bảng hiện hành từ context |
| [generate_configs.py](../../scripts/generate_configs.py) | Sinh 8 config, 2 khối P6 và bảng liên quan; bảo vệ P0–P5 khỏi thay đổi ngoài ý muốn |
| [validate_network.txt](../../evidence/validate_network.txt) | Output thực tế của validator, có hash file |
| [p6_preservation.json](../../evidence/p6_preservation.json) | Hash trước/sau cập nhật: bảo toàn P0–P5, context và các file .pkt |

Không có WAN/BGP/VPN/DHCP/ACL/VoIP/QoS, default route, DHCP relay, EtherChannel hay quản trị từ xa. VLAN voice 60/61 chỉ được chuẩn bị ở lớp LAN. Không tạo IP quản trị Access ở bản cơ sở; hai IP .17.10/.18.10 mới chỉ được kiểm tra xung đột. Dùng CLI console trong PT.

Workspace có `topology/DoAnThietKeMang.pkt` và `topology/NT113_Moc03B_HQ_LAN.pkt`. Mục 23 ghi nhận file thứ hai đang mở trong PT; tên file không chứng minh đã cấu hình hoặc đã có backup 3A. Các file .pkt chỉ được đọc byte để tính hash, không phân tích nhị phân, mở GUI hay chỉnh sửa. Mapping lấy từ context v2 (CDP và ảnh endpoint đã được xác nhận), không phải phiên thu thập mới của script. Không sử dụng Git.

## 2. Trước khi bắt đầu — checkpoint P0

1. Dùng bản topology hiện hành `topology/NT113_Moc03B_HQ_LAN.pkt` theo mục 23; không quay về bản cũ chỉ vì tên mốc. Kiểm tra đúng topology HQ và tên 8 switch, 7 endpoint. Ghi phiên bản ứng dụng ở Help > About; `show version` là phiên bản IOS mô phỏng, không thay thế phiên bản ứng dụng.
2. Trước khi thay đổi, lưu cấu hình hiện tại trên từng switch bằng `enable`, rồi `copy running-config startup-config`; tại `Destination filename [startup-config]?` nhấn Enter. Xác minh backup 3A đã có và mở lại được. Nếu vẫn ở trạng thái 3A thì Save As một bản backup 3A; nếu đã chạy các pha trước, lưu bản dự phòng trước P6 có tên/thời gian riêng, không ghi đè hoặc gọi nhầm trạng thái hiện tại là 3A.
3. Thu `show running-config`, `show version`, `show cdp neighbors`, `show ip interface brief` trên 8 switch. Bộ lệnh này giả định trạng thái 3A gần mặc định, chỉ có hostname và thử `ip routing`/`no switchport`. Nếu đã có cấu hình VLAN/OSPF/HSRP khác, dừng để đối chiếu log; đây không phải script reset hay xóa cấu hình cũ.
4. Đối chiếu cổng trong [port_map.md](port_map.md). Không đổi dây theo bảng dự kiến cũ. Fa0/1 và Fa0/2 trên **cả HQ-AA1 và HQ-AB1** là trunk, tuyệt đối không dùng làm access port.
5. Paste riêng khối P0 vào từng switch để đặt hostname. Từ dấu `>` chạy `enable` để tới `#`; các khối trong file bắt đầu bằng `configure terminal`, kết thúc bằng `end`. Không copy dấu prompt, dấu backtick Markdown hay output CLI. Dòng `!` trong file là chú thích IOS.

**Quy tắc xuyên suốt:** paste một khối nhỏ, xem lỗi, rồi kiểm tra. Làm xong **cùng một pha trên toàn bộ nhóm switch** mới chuyển pha; không paste trọn một file rồi chuyển thiết bị. Nếu PT bỏ sót dòng khi paste, chia tiếp theo từng interface. Khi gặp `% Invalid input`, `% Incomplete command` hoặc lỗi khác, dừng đoạn đó, nhập `end`, ghi nguyên lệnh/prompt/lỗi và trạng thái hiện tại. Không tiếp tục bật port khi bước chuyển L3/trunk/STP trước đó bị lỗi.

## 3. Thứ tự triển khai có điểm dừng

Thứ tự thiết bị trong nhóm L3: **C1 → C2 → DA1 → DA2 → DB1 → DB2**. Nhóm L2: **DA1 → DA2 → DB1 → DB2 → AA1 → AB1**; mọi tên đều có tiền tố `HQ-`.

| Pha trong file | Thiết bị | Thực hiện và điều kiện chuyển tiếp |
|---|---|---|
| P1A | Cả 6 L3 | Shutdown đúng 18 đầu cổng của 9 link L3. Hoàn tất cả sáu trước P1B. Các trunk không bị shutdown ở pha này. |
| P1B | Cả 6 L3 | `ip routing`, `no switchport`, gán /30; giữ shutdown. Kiểm tra đủ hai đầu mọi link đã routed trước P1C. |
| P1C | Cả 6 L3 | `no shutdown` các routed port; kiểm tra link và ping trực tiếp /30. |
| P2 | Cả 6 L2 | Tạo VLAN theo khu; cấu hình trunk 802.1Q với đúng allowed list, giữ trunk shutdown. |
| P3A | Cả 6 L2 | Rapid PVST+, priority root 24576, secondary 28672, Access 32768. Nếu mode bị từ chối, chưa bật trunk; xem file tùy chọn. |
| P3B | Cả 6 L2 | Chỉ khi P3A hoàn tất mới bật 12 đầu của 6 trunk; kiểm tra STP chống vòng lặp. |
| P4 | 4 Distribution | Tạo SVI .2/.3; HSRP VIP .1, group bằng VLAN, priority 110/100 và preempt cơ bản. |
| P5 | Cả 6 L3 | Loopback /32, router-id, OSPF 1/Area 0; SVI và loopback passive tường minh. |
| P5B riêng | Cả 6 L3 | Xác minh và áp reference bandwidth 100000 Mbps theo [ADVANCED_OPTIONAL.md](ADVANCED_OPTIONAL.md). Nếu không hỗ trợ, ghi rõ giới hạn và dùng cùng giá trị cơ sở trên cả sáu. |
| P6 riêng | Endpoint và Access | Mapping đã chốt. Sau các pha trước, paste HQ-AA1-P6.txt vào AA1 và HQ-AB1-P6.txt vào AB1; đặt IP tĩnh rồi kiểm thử. |

Không shutdown hàng loạt cổng chưa rõ. P1A/P1B cô lập liên kết trước khi chuyển mode, tránh L2 qua Core trong quá trình triển khai. P2–P3 tạm mất kết nối L2 là có chủ đích. Chỉ lưu startup-config sau khi **toàn bộ pha** đã được kiểm tra; riêng chuỗi P1A/B/C và P2/P3A/B nên coi là một checkpoint, không lưu trạng thái dở dang có port shutdown làm bản hoàn chỉnh.

### P1: routed port và ping /30

Tại P1B, dùng các lệnh sau ở privileged EXEC; thay interface bằng cổng đang kiểm tra:

```text
show ip interface brief
show interfaces FastEthernet0/1 switchport
show running-config
```

Mong đợi `Switchport: Disabled` ở tất cả cổng L3; IP/mask đúng bảng. Nếu cú pháp `show ... switchport` không hỗ trợ, gửi lỗi và running-config; không suy ra mode từ riêng IP brief. Sau P1C, 9 link phải up/up ở cả hai đầu. Ping từ **cả hai đầu** tới IP /30 của đầu đối diện trong bảng (18 chiều). Ví dụ từ C1 ping `10.100.0.6`, từ DA1 ping `10.100.0.5`; C1 ping `10.100.0.2` và C2 ping `10.100.0.1`. Chưa cần OSPF cho các ping này.

### P2–P3: VLAN/trunk/STP

```text
show vlan brief
show interfaces trunk
show spanning-tree
show spanning-tree vlan 10
```

`show interfaces trunk` có thể chưa liệt kê cổng khi P2 giữ shutdown; kiểm tra đầy đủ sau P3B. Khu A chỉ mang 10,20,60,70,80; khu B chỉ mang 30,40,50,61,81. 3560 có lệnh chọn encapsulation dot1q trước mode trunk; 2960 không có dòng đó trong file. Native VLAN 1 đồng nhất hai đầu, không mang lưu lượng endpoint VLAN 1; không đổi native VLAN đơn phương.

Kỳ vọng mỗi Distribution có trunk Fa0/3 và Fa0/4; mỗi Access có trunk Fa0/1 và Fa0/2. Core không có trunk/VLAN người dùng. VLAN mặc định hệ thống còn hiện trong `show vlan brief` không phải lỗi. Trunk thường không được liệt kê như access port của một VLAN trong lệnh này.

Với mỗi VLAN, root phải đúng bảng sau; peer là secondary. Các tam giác L2 có đường alternate/discarding là bình thường. Không yêu cầu mọi cổng đều forwarding; không ép cổng bị block thành PortFast. Xác minh bằng CLI, không kết luận từ màu đèn.

| Khu | VLAN | HSRP Active dự kiến / STP root | Standby / secondary |
|---|---|---|---|
| A | 10,60,70 | HQ-DA1 | HQ-DA2 |
| A | 20,80 | HQ-DA2 | HQ-DA1 |
| B | 30,61 | HQ-DB1 | HQ-DB2 |
| B | 40,50,81 | HQ-DB2 | HQ-DB1 |

### P4: SVI/HSRP

```text
show ip interface brief
show standby brief
show standby
```

Mỗi Distribution có 5 SVI; tổng 20 SVI và 10 nhóm HSRP. SVI .2 trên DA1/DB1, .3 trên DA2/DB2; VIP .1. Mỗi VLAN có đúng một Active và một Standby, group theo VLAN, preempt bật, priority 110/100. Peer hiện đúng IP vật lý. SVI phải up/up khi VLAN tồn tại và có port/trunk phù hợp đang forwarding; `no shutdown` một mình chưa bảo đảm line protocol up. Ping VIP và SVI peer từ Distribution chỉ chứng minh đường L3/L2 của switch, chưa chứng minh PC truy cập được.

### P5: loopback và OSPF

```text
show ip ospf neighbor
show ip ospf
show ip protocols
show ip route
show ip interface brief
```

Kỳ vọng **mỗi Core 5 neighbor FULL**, mỗi Distribution 2 neighbor FULL khi toàn bộ 9 link hoạt động; tổng 18 dòng neighbor nhìn từ 6 switch (9 quan hệ hai chiều). Không có neighbor trên SVI hay Access. Ethernet giữ network type mặc định: FULL/DR hoặc FULL/BDR là bình thường; không bắt buộc FULL/- và không thêm `ip ospf network point-to-point` vào cơ sở.

Router ID lần lượt 10.100.2.1–6 theo bảng. Loopback /32 phải được quảng bá; kiểm tra ping loopback khác từ mỗi switch. Core phải học đủ 10 subnet VLAN khi các SVI up; Distribution có 5 VLAN cục bộ dạng connected và học 5 VLAN khu kia qua OSPF. Có thể có nhiều next-hop bằng cost; không yêu cầu một đường cố định. Chưa có WAN nên không có default route từ bộ cấu hình này, không ép tạo `0.0.0.0/0`.

`passive-interface` được khai báo từng SVI và Loopback0 **trước** network statements. Đây là phương án tương thích được context cho phép, không tạo adjacency với endpoint. File tùy chọn có cách dùng passive default nếu parser hỗ trợ. Không mặc định coi reference bandwidth cơ sở là 100000; phải xác minh P5B trên cả sáu và ghi giá trị thực tế.

### P6: cấu hình endpoint theo mapping đã xác minh

Ảnh `image(20261202-082605).webp` được context v2 mục 16.3/23 xác nhận; không còn điều kiện chờ mapping. Đầu xa của mỗi PC/Server là Fa0.

| Switch | Cổng | Endpoint | VLAN |
|---|---|---|---:|
| HQ-AA1 | Fa0/3 | PC-A-KD1 | 10 |
| HQ-AA1 | Fa0/4 | PC-A-KD2 | 10 |
| HQ-AA1 | Fa0/5 | PC-A-TC | 20 |
| HQ-AA1 | Fa0/6 | SRV-HQ | 70 |
| HQ-AB1 | Fa0/3 | PC-B-VH | 30 |
| HQ-AB1 | Fa0/4 | PC-B-IT | 40 |
| HQ-AB1 | Fa0/5 | PC-B-NS | 50 |

1. Hoàn tất và kiểm tra các pha trước P6 theo bảng thứ tự. Nếu đã triển khai P0–P5 thành công, **không paste lại** chỉ vì cập nhật này. Nếu chưa triển khai, không bỏ qua chúng để chạy ngay P6.
2. Trên HQ-AA1, vào privileged EXEC (`enable` từ dấu `>`), paste [HQ-AA1-P6.txt](HQ-AA1-P6.txt). Trên HQ-AB1 làm tương tự với [HQ-AB1-P6.txt](HQ-AB1-P6.txt). Mỗi file là một block `configure terminal` → `end`, không có placeholder và không cần bỏ comment. Không paste nhầm file giữa hai switch.
3. Các khối gán description, access mode, VLAN và `no shutdown` cho đúng bảy cổng. Fa0/1–2 vẫn là trunk và không bị chạm tới. Không dùng ENDPOINT_TEMPLATE.txt cũ để cấu hình.
4. PortFast/BPDU Guard vẫn tách trong [ADVANCED_OPTIONAL.md](ADVANCED_OPTIONAL.md) vì chưa có bằng chứng hỗ trợ CLI. Chỉ áp trên bảy cổng endpoint đã chốt nếu lệnh được hỗ trợ; không áp lên trunk hoặc bật toàn cục.
5. Trên PC/Server: Desktop > IP Configuration > Static, nhập [IP/mask/default gateway](endpoint_ip.md). Để DNS trống, kiểm tra bằng IP. Chưa bật DHCP hay dịch vụ khác.
6. Thu `show vlan brief`, `show interfaces trunk` trên cả hai Access, và `show interfaces FastEthernet0/N switchport` cho từng cổng endpoint (N theo bảng). VLAN 10 phải có AA1 Fa0/3–4; VLAN 20 có Fa0/5; VLAN 70 có Fa0/6. AB1 VLAN 30/40/50 lần lượt có Fa0/3/4/5. Các cổng đó phải ở access mode; Fa0/1–2 vẫn trunk với allowed list cũ.
7. Sau khi STP/ARP ổn định, thử gateway từ cả bảy endpoint, KD1 ↔ KD2, liên VLAN/liên khu và từng PC ↔ SRV-HQ theo phần 4. Lưu output thật vào `evidence/`. Chỉ lưu startup-config sau khi kiểm tra ổn định.

Validator kiểm tra mapping, không trùng cổng, không đụng uplink và nội dung hai file P6 đối chiếu context v2; nó không thao tác dây thật hay chứng minh ping thành công.

## 4. Kiểm thử sau cấu hình — chưa có kết quả thực nghiệm

Chỉ bắt đầu khi P1–P6 đạt điều kiện. Nếu ARP/STP đang hội tụ, chờ và lặp lại ping, ghi cả lần đầu/lần sau; không xóa lỗi khỏi bằng chứng. Tiêu chí chức năng: sau ổn định, các lượt ping lặp lại thành công; ghi số gói gửi/nhận thực tế, không ấn định thời gian hội tụ chưa đo.

| Bài thử | Thao tác | Tiêu chí cần quan sát |
|---|---|---|
| /30 | Ping hai chiều 9 link | Đúng IP, link up/up, ping đầu trực tiếp thành công |
| Gateway | Mỗi endpoint ping VIP trong bảng | Cả 7 endpoint tới gateway thành công |
| Cùng VLAN | PC-A-KD1 ↔ PC-A-KD2 | 10.10.0.10 ↔ 10.10.0.11 thành công |
| Liên VLAN cùng A | PC-A-KD1 ↔ PC-A-TC | 10.10.0.10 ↔ 10.10.2.10 thành công |
| Liên VLAN cùng B | PC-B-VH ↔ PC-B-IT ↔ PC-B-NS | Các cặp .4.10/.6.10/.7.10 thành công |
| Liên khu | PC-A-KD1 ↔ PC-B-VH; PC-A-TC ↔ PC-B-IT | Hai chiều thành công qua mạng L3 |
| Máy chủ | Từng PC ping 10.10.16.10; SRV-HQ ping các PC | Hai chiều thành công, gateway server là 10.10.16.1 |
| OSPF/HSRP/STP | Thu các show ở trên trên đúng thiết bị | Neighbor, route, VIP, Active/Standby, root khớp kế hoạch |

Không có endpoint ở 60/61/80/81: chỉ xác minh VLAN/trunk/SVI/HSRP/route, **không ghi đã kiểm thử lưu lượng endpoint** ở các VLAN này. Một PC duy nhất ở mỗi VLAN 20/30/40/50/70 cũng không đủ thử hai endpoint cùng VLAN đó.

### Failover cơ bản — từng lỗi riêng, luôn phục hồi trước bài kế tiếp

Trước mỗi bài lưu ảnh/log baseline và bảo đảm đã lưu cấu hình tốt. Không `copy running-config startup-config` khi đang giả lập sự cố.

**A. Mất một uplink L3 của DA1:** từ CLI DA1:

```text
configure terminal
interface FastEthernet0/1
 shutdown
end
```

Lặp ping từ PC-A-KD1 tới PC-B-VH và SRV-HQ; lưu `show ip ospf neighbor`, `show ip route`, `show standby brief`. Dự kiến DA1 còn neighbor C2, đường liên khu phục hồi qua uplink còn lại; vai HSRP không đổi chỉ vì mất một uplink. C1 còn 4 neighbor, DA1 còn 1; những thiết bị khác giữ số neighbor nếu không có lỗi khác. Đây là tiêu chí dự kiến, phải đối chiếu CLI thật.

Phục hồi ngay:

```text
configure terminal
interface FastEthernet0/1
 no shutdown
end
```

Chờ đủ neighbor/route và ping trở lại baseline mới làm tiếp.

**B. HSRP riêng VLAN 10:** trên DA1 (Active đã xác minh) shutdown `interface Vlan10`; các trunk vẫn hoạt động. Quan sát DA2 trở thành Active group 10, PC-A-KD1/KD2 ping VIP và liên khu phục hồi. Sau đó `no shutdown` Vlan10 trên DA1; với priority/preempt cơ bản, DA1 dự kiến lấy lại Active. STP root không đổi trong bài này: đây là thử gateway, không phải thử hỏng cả Distribution.

**C. STP/uplink Access:** trên AA1, `show spanning-tree vlan 10` xác định uplink đang forwarding về root. Shutdown **đúng cổng đang forwarding đã quan sát** (Fa0/1 hoặc Fa0/2), ghi tên cổng trước khi làm; quan sát đường còn lại chuyển forwarding và PC vẫn tới gateway/liên khu sau hội tụ. `no shutdown` đúng cổng vừa thử rồi kiểm tra hồi phục. Không chọn cổng bằng phỏng đoán từ màu đèn.

**D. Hỏng cả Distribution (tùy điều kiện GUI):** sau khi A–C đạt và startup-config đã lưu, có thể tắt nguồn DA1 trong PT nếu model có thao tác đó. Nếu GUI không hỗ trợ, bỏ qua và ghi chưa thử; không xóa thiết bị. Quan sát DA2 nhận các nhóm 10/60/70, thành root các VLAN đó sau hội tụ và ping của PC khu A phục hồi. Bật lại DA1, đợi OSPF/HSRP/STP hội tụ, kiểm tra mọi vai trò và ping. Không coi bài B tương đương bài D.

**Giới hạn cần ghi:** bản cơ sở chưa track cả hai uplink. Nếu DA1 mất cả hai đường Core nhưng vẫn còn L2, HSRP có thể giữ Active; đường liên khu có thể bị mất. Không dùng tình huống đó làm bài kỳ vọng PASS trước khi xác minh phần tracking riêng. Tracking link-state cũng chưa chứng minh reachability khi đường vật lý vẫn up.

## 5. Lưu kết quả và tiêu chí hoàn tất

Sau từng checkpoint ổn định: ở `#` chạy `copy running-config startup-config`, Enter xác nhận filename. Sau khi mọi lỗi thử đã được phục hồi, lưu cả 8 switch và **Save As** `topology/NT113_Moc03B_HQ_LAN.pkt`; giữ bản 3A riêng. Mở lại bản lưu để xác minh cấu hình còn tồn tại.

Mốc 3B triển khai chỉ được đánh dấu đạt khi:

- 15 link đúng mapping và đúng mode, 7 endpoint được xác minh; đủ 22 dây theo mô hình.
- Không có lỗi syntax chưa xử lý; ghi model/version PT và các lệnh không hỗ trợ.
- Trunk/VLAN đúng khu, STP đúng root, HSRP đúng VIP/vai trò, OSPF đủ neighbor/route, không adjacency trên SVI.
- Đủ ping baseline và failover A/B/C có bằng chứng; mọi link/SVI được phục hồi. Bài D ghi riêng đã/chưa thử.
- Ghi rõ trạng thái P5B, tracking/preempt delay và các khác biệt simulator; không tuyên bố dự phòng nâng cao đã đạt khi chưa thử.
- Đã lưu startup-config, bản .pkt 3B và log thật. Không dùng output Python làm bằng chứng ping/HSRP/OSPF chạy.

Lưu output thật theo tên như `evidence/P1_HQ-C1.txt`, `P4_HQ-DA1.txt`, `P5_HQ-C1.txt`, `P6_endpoint_mapping.txt`, `ping_baseline.txt`, `failover_A.txt`; ghi thiết bị, pha, thao tác, trước/sau, thời gian ICT và kết quả. Những file này **chưa được tạo giả** trong bộ bàn giao.

## 6. Chạy lại validator

Tại PowerShell trong `D:\NT113_Workspace`:

```powershell
python scripts/validate_network.py --report evidence/validate_network.txt --self-test
```

Không cần thư viện ngoài. Mã thoát 0 = kiểm tra tĩnh đạt; 1 = lỗi. Kết quả cập nhật P6: **PASS, 1067 assertions, 0 errors**, 15 phép thử chèn lỗi đều bị phát hiện. Kiểm tra 6 khối cấp phát cấp cao, 25 prefix HQ, 61 địa chỉ duy nhất, 22 link/37 đầu cổng switch + 7 NIC endpoint; cấu hình P0–P5 trong 8 file và hai khối P6. VIP dùng chung trên hai SVI là một định danh logic, không báo trùng giả. Kiểm tra thêm 4 IP dịch vụ dự trữ và 2 IP quản trị đề xuất, nhưng không cấu hình chúng.

Phạm vi validator là LAN HQ 3B và tính tách biệt các khối cấp phát tổng; chưa kiểm toán mọi subnet chi nhánh/WAN/VPN tương lai. Bộ parser kiểm tra các thuộc tính cần thiết của file sinh ra, **không phải bộ mô phỏng hoặc parser IOS đầy đủ**. Các phép self-test sửa bản sao trong RAM, không đổi file cấu hình.

`python scripts/generate_configs.py` đọc bảng context **v2**, sinh bộ cấu hình và hai file P6; mặc định từ chối ghi đè. Chỉ dùng `--overwrite` sau khi đã đọc và lưu thay đổi thủ công cần giữ. File không đổi sẽ được bỏ qua; nếu P0–P5 hiện có khác nội dung dự kiến, generator dừng để rà soát riêng, kể cả khi có `--overwrite`. Script không sinh lại README, file tùy chọn hay log kiểm thử thật. Nếu sửa config sau này, chạy lại validator và đối chiếu hash trong báo cáo.

## 7. Điểm còn chờ và tài liệu tham khảo

Mapping cả 22 liên kết đã chốt theo context v2. Còn chờ version ứng dụng PT, bằng chứng backup/startup-config, hỗ trợ CLI và kết quả triển khai. Đã đủ dữ liệu sinh P6 cố định; chưa đủ bằng chứng kết luận mạng đã hoạt động. Bộ này dừng tại chuẩn bị Mốc 3B; người dùng triển khai và gửi log trước bước tiếp theo.

Cisco phân biệt khả năng IOS và phần mô phỏng trong [Packet Tracer FAQ](https://tutorials.ptnetacad.net/help/default/faqTroubleShoot.htm). Cú pháp định tuyến tham khảo [Catalyst 3560 IP Unicast Routing](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst3560/software/release/15-0_1_se/configuration/guide/scg3560/swiprout.html). Tài liệu thật không chứng minh parser PT trên máy này hỗ trợ lệnh. Không thay đổi model/kiến trúc hoặc hạ Rapid PVST+ sang PVST+ mà không ghi nhận khác biệt.
