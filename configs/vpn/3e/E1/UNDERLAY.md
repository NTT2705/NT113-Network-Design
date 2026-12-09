# E1 — đường public tới VPN peer, chưa cấu hình VPN

Chạy kiểm tra trên bản làm việc 3E; baseline 3D giữ nguyên. E1 không có tunnel, crypto map, route private mới hoặc sửa NAT. BR1 là mẫu đầu tiên; BR2/BR3 chỉ làm sau khi cách sửa route BR1 được xác nhận.

## Port/IP đã thống nhất

| Router | WAN | IP/mask | Peer ISP / next-hop | Vai trò |
|---|---|---|---|---|
| HQ-E | Serial0/3/0 | 192.0.2.2/30 | ISP1 192.0.2.1, S0/2/0 | Hub primary |
| HQ-E | Serial0/3/1 | 198.51.100.2/30 | ISP2 198.51.100.1, S0/3/0 | Public secondary; chưa có dự phòng VPN |
| BR1-E | Serial0/3/0 | 203.0.113.2/30 | ISP1 203.0.113.1, S0/2/1 | Spoke 1 |
| BR2-E | Serial0/3/0 | 203.0.113.6/30 | ISP1 203.0.113.5, S0/3/0 | Spoke 2 |
| BR3-E | Serial0/3/0 | 203.0.113.10/30 | ISP1 203.0.113.9, S0/3/1 | Spoke 3 |

Mask mọi link trên: 255.255.255.252. Serial0/3/1 ở branch tiếp tục để trống. ISP1 Gi0/0 198.18.0.1/30 ↔ ISP2 Gi0/0 198.18.0.2/30, không sửa.

## Điểm lệch giữa file và runtime cần xác minh

File D1 CLI/Merge hiện có **đủ cả 6 route forwarding fully specified** (`Serial0/3/0` + next-hop) lẫn 6 route `/32 Null0 254`. Nhưng context 29.6/30.5 ghi nhận ở runtime branch các /32 tới HQ đang là Null0, route forwarding chưa có hiệu lực. Không kết luận Merge lỗi hoặc CLI không hỗ trợ khi chưa có output mới.

`/32 Null0 AD254` vẫn thắng default `/0 AD1` do longest-prefix match. AD chỉ so sánh các đường cho cùng prefix, không làm default thắng /32. Không xóa /32 Null0 rồi dựa hoàn toàn vào default.

Thu tại **từng branch**, trước mọi delta:

```ios
enable
show running-config
show ip interface brief
show ip route
show ip route 192.0.2.2
show ip route 198.51.100.2
show ip route 203.0.113.1
show ip nat statistics
show access-lists
```

Dòng cuối lookup next-hop dùng `.1` cho BR1, `.5` cho BR2, `.9` cho BR3. Nếu PT không hỗ trợ lookup theo IP hoặc pipe, dùng toàn bộ `show ip route`/`show running-config`. Cần thấy connected /30 đúng trên Serial0/3/0 up/up và ping được next-hop cục bộ.

| Trạng thái thực tế | Thao tác |
|---|---|
| /32 forwarding AD1 đã active, đúng ISP next-hop | Không thêm hoặc xóa route; chuyển sang kiểm tra ping |
| /32 chỉ chọn Null0, next-hop ISP connected và ping được | Thử 2 route next-hop-only AD1 dưới đây bằng CLI; quan sát mọi lỗi |
| Serial down, connected /30 thiếu, IP sai hoặc next-hop không reachable | Dừng delta; thu interface/route/ping để xử lý link hiện tại, không xóa Null0 |
| Forwarding route có trong running-config nhưng inactive | Thu cả running-config/RIB; kiểm tra next-hop, rồi mới thử next-hop-only. Chưa rõ nguyên nhân thì không sửa rộng |

## Delta có điều kiện — BR1 trước

Mở [BR1-E-PEER-ROUTES-CLI.txt](BR1-E-PEER-ROUTES-CLI.txt). Từ `BR1-E#` chỉ nhập:

```ios
configure terminal
ip route 192.0.2.2 255.255.255.255 203.0.113.1
ip route 198.51.100.2 255.255.255.255 203.0.113.1
end
show ip route 192.0.2.2
show ip route 198.51.100.2
```

Kỳ vọng (chưa quan sát): hai /32 static AD1 resolve next-hop 203.0.113.1 qua connected Serial0/3/0. Hai dòng Null0 AD254 vẫn nằm trong running-config nhưng không được chọn khi route AD1 hợp lệ. Next-hop-only là phương án cú pháp cần kiểm chứng; không bảo đảm sửa được nguyên nhân runtime trước khi thử.

Sau BR1 đạt, tương tự [BR2-E-PEER-ROUTES-CLI.txt](BR2-E-PEER-ROUTES-CLI.txt) qua 203.0.113.5 và [BR3-E-PEER-ROUTES-CLI.txt](BR3-E-PEER-ROUTES-CLI.txt) qua 203.0.113.9. Không nhập lại toàn bộ D1. Không xóa route fully specified sẵn có chỉ để làm cấu hình đẹp.

Rollback chỉ khi **hai dòng next-hop-only vừa thêm không tồn tại trước đó**, dùng `no` trước đúng hai dòng `ip route` vừa thêm, giữ nguyên tất cả route cũ. Nếu route đã tồn tại trước phiên này thì không xóa. Không lưu startup-config khi đang lỗi; chỉ lưu sau kiểm tra thành công.

## HQ và ISP — E1 chỉ đọc, không thay BGP/PAT

Trên HQ-E:

```ios
show ip interface brief
show ip route
show ip route 203.0.113.2
show ip route 203.0.113.6
show ip route 203.0.113.10
show ip bgp summary
show ip ospf neighbor
show ip ospf database external
show ip nat statistics
show access-lists
```

Theo baseline, đường HQ trả về ba branch dùng default BGP via 192.0.2.1/S0/3/0; không có tunnel để recursive lúc này. Không cần thêm route HQ nếu lookup/ping xác nhận đúng. Trước E2 sẽ xem lại việc ghim /32 public branch vào underlay cùng phương án tunnel; chưa tạo delta HQ trong E1. Nếu default hiện không đúng baseline, thu output và dừng, không tự bật ISP2 hoặc route private qua ISP.

Kiểm tra route trên ISP nếu ping có lỗi:

| Router | Lookup | Đường theo D1 cần quan sát |
|---|---|---|
| ISP1 | 192.0.2.2 | Connected 192.0.2.0/30, S0/2/0 |
| ISP1 | 198.51.100.2 | Static 198.51.100.0/30 via 198.18.0.2, Gi0/0 |
| ISP1 | 203.0.113.2 / .6 / .10 | Ba connected /30 trên các Serial branch tương ứng |
| ISP2 | 203.0.113.2 / .6 / .10 | Static ba /30 via 198.18.0.1, Gi0/0 |
| ISP2 | 192.0.2.2 | Static 192.0.2.0/30 via 198.18.0.1 |
| ISP2 | 198.51.100.2 | Connected 198.51.100.0/30, S0/3/0 |

Dùng `show ip route <đích>` và `show running-config`; không cấu hình LAN private trên ISP. Không advertise LAN/OSPF vào BGP.

## Ping có source — tiêu chí E1

Thử BR1 trước với bốn cặp nguồn/đích dưới đây (5 echo mỗi lượt), rồi BR2/BR3 nếu BR1 đạt:

| Router phát | Source | Target |
|---|---|---|
| BR1-E | 203.0.113.2 | 192.0.2.2 rồi 198.51.100.2 |
| HQ-E | 192.0.2.2 rồi 198.51.100.2 | 203.0.113.2 |
| BR2-E | 203.0.113.6 | 192.0.2.2 rồi 198.51.100.2 |
| HQ-E | 192.0.2.2 rồi 198.51.100.2 | 203.0.113.6 |
| BR3-E | 203.0.113.10 | 192.0.2.2 rồi 198.51.100.2 |
| HQ-E | 192.0.2.2 rồi 198.51.100.2 | 203.0.113.10 |

Nếu cú pháp inline được PT hỗ trợ, mẫu: `ping 192.0.2.2 source 203.0.113.2`. Nếu bị từ chối, dùng **extended ping tương tác** tại privileged EXEC: gõ `ping`, trả lời Protocol = Enter (ip), Target = đích, Repeat = 5, Size = Enter, Timeout = Enter, Extended commands = `y`, Source address or interface = IP nguồn trong bảng; các tùy chọn sau giữ mặc định bằng Enter, Sweep = `n`. Đọc prompt thực tế, không paste mù cả dãy câu trả lời. Nếu không có tùy chọn source, ghi rõ hạn chế; ping mặc định không đủ chứng minh đã kiểm tra cả hai WAN source HQ.

Mục tiêu đầy đủ: 12 ca có source xác định, mỗi ca 5/5 lượt cuối, lưu cả lỗi/retry. E2 primary HQ–BR1 có thể chuẩn bị khi cặp primary BR1↔192.0.2.2 đạt và E0 rõ ràng; ca secondary chưa đạt phải để mở, không báo dual-tunnel readiness. Không chờ kết quả BR2/BR3 để sửa lỗi BR1.

Ping source 198.51.100.2 tại HQ vẫn có thể đi ra ISP1 theo global RIB; đường về nguồn này qua ISP2. Đây là reachability của IP WAN2, **không phải kiểm thử chuyển egress/failover ISP2**. Không thay BGP/NAT để ép kết quả. ICMP public đạt chưa chứng minh ESP hoặc UDP 500/4500 hoạt động; E2 phải có IPsec SA/counters và traffic được mã hóa.

## Bảo toàn private discard, NAT và hồi quy

Giữ trên cả bốn Edge:

```ios
ip route 10.0.0.0 255.0.0.0 Null0 254
ip route 172.16.0.0 255.240.0.0 Null0 254
ip route 192.168.0.0 255.255.0.0 Null0 254
```

Đây là các dòng **đối chiếu**, không phải yêu cầu nhập lại. Giữ hai public peer /32 Null0 trên mỗi branch. Floating route không phải SLA tracking: next-hop connected còn hợp lệ chưa có nghĩa đường xa còn hoạt động. Không tuyên bố tự động failover chỉ từ AD254.

Giữ nguyên ACL NAT_HQ tại HQ và NAT_BRANCH trên từng branch: deny từ source site tới RFC1918 trước permit Internet; giữ một interface overload S0/3/0 mỗi Edge. ACL deny cho NAT là **miễn NAT, không chặn forwarding**; private discard mới ngăn lưu lượng liên site đi ra default ở giai đoạn này. Nếu sau này dùng policy-based IPsec, phải thiết kế route LAN xa cụ thể cùng crypto ACL/map và kiểm tra fail-closed; không thêm route private qua ISP trước khi bảo vệ IPsec sẵn sàng. Với GRE, cũng phải chứng minh outer GRE thực sự được mã hóa, không để fallback plaintext rồi báo đạt.

Hồi quy ngắn sau delta route:

- PC-A-KD1 ping 198.18.1.1 và 198.18.2.1 (đồng thời bổ sung ca 3/4 còn thiếu).
- BR1-PC10 ping gateway 10.20.0.1 và hai loopback ISP; sau khi sửa BR2/BR3, làm tương tự trên PC10, gateway 10.30.0.1/10.40.0.1.
- Trên Edge tương ứng: `show ip nat statistics`, `show ip nat translations`, `show access-lists`; ghi counter trước/sau, entry có thể đã hết hạn. Không clear NAT/counters hoặc đổi timeout.
- HQ-E giữ 2 neighbor FULL, hai Core mỗi thiết bị giữ 6 FULL và default O*E2. Chỉ dùng show; không chạy lại lệnh toggle OSPF khi đang hoạt động.
- Trên BR1 lookup 10.10.0.10 và HQ lookup 10.20.0.10: trước VPN không có đường private inter-site hợp lệ; dự kiến rơi vào 10/8 Null0 nếu không có route khác. Nếu có route bất ngờ, thu log, không xóa mù. Chưa yêu cầu PC liên site ping thành công ở E1.

## Checklist bàn giao

- [ ] Đúng hostname/bản làm việc, đã thu cấu hình trước thay đổi.
- [ ] BR1 hai /32 active qua ISP1, backup Null0 và ba private discard còn nguyên.
- [ ] HQ lookup BR1 trả về ISP1; ping primary hai chiều có source đạt; kết quả secondary ghi riêng.
- [ ] Nếu làm BR2/BR3: kiểm tra tương tự; không suy kết quả từ BR1.
- [ ] Internet/NAT và OSPF HQ không hồi quy; retry KD1 có kết quả thật.
- [ ] E0 có output đủ để chọn ứng viên; chưa tuyên bố VPN hoạt động hoặc chuyển E2 tự động.

Mọi ô trên hiện **chưa có kết quả E1 mới**. Lưu log thật theo thiết bị, phase, nguồn/đích; không dùng kết quả tĩnh Python thay thế ping Packet Tracer.
