# Checklist 3D — BGP cơ bản, chuyển dự phòng thủ công

## Hiện có

- [x] Người dùng xác nhận phần cứng/mapping Serial và WAN đã nối, 5 Serial ISP DCE V.35.
- [x] PoC chấp nhận router bgp/neighbor remote-as; prefix-list/route-map/NAT route-map không hỗ trợ.
- [x] Người dùng xác nhận CLI chấp nhận ip nat inside source list 1 interface GigabitEthernet0/0 overload, không báo lỗi. Chưa có kết quả PC PAT/translation; ACL tên + Serial của D3 vẫn kiểm tra khi import.
- [ ] Serial up/up, ping /30/inter-ISP: chưa có log.
- [ ] LAN 3C sẵn sàng; Core link và tích hợp HQ kiểm tra riêng.

## D1

- [ ] D1 giữ nguyên, IP/HDLC/clock đúng; branch chỉ dùng Serial0/3/0.
- [ ] Ping peer trực tiếp và ISP1↔ISP2 đạt; chưa kỳ vọng HQ có default trước D2.
- [ ] OSPF chỉ private, không adjacency public; không sửa LAN để thử WAN.

## D2

- [ ] ISP chỉ originate /0 từ static Null0 AD254; không phải Internet thật.
- [ ] HQ chỉ cấu hình ISP1 neighbor, Established, một prefix /0, BGP default qua 192.0.2.1.
- [ ] ISP2 chưa Established là đúng profile ISP1; không bật cả hai peer HQ.
- [ ] Không network/redistribute tại HQ, không private prefix BGP, không BGP ISP1↔ISP2.
- [ ] Public peer HQ/branch tới được hai chiều với source WAN; ping source không chứng minh egress VPN.

## D3/D4

- [ ] Full ACL tên + interface overload được chấp nhận; roles/private exemptions đúng.
- [ ] HQ đúng một overload NAT_HQ qua S0/3/0; branch overload S0/3/0.
- [ ] D4 chỉ sau D2/D3 đạt: CC default về Edge; OSPF default HQ có điều kiện RIB, không always.
- [ ] PC ping 198.18.1.1 và 198.18.2.1; translation phải có IP PC và outside đúng.
- [ ] PC HQ chỉ thử sau tích hợp Core riêng được phép; không suy từ router ping.

## Dự phòng thủ công

- [ ] Ngắt riêng HQ-E S0/3/0, không tắt ISP1; ghi mất route trước thao tác, không gọi là auto failover.
- [ ] SELECT-ISP2: bỏ peer ISP1 trước thêm ISP2; xác nhận đúng một peer, default 198.51.100.1 và public probes.
- [ ] Route đổi chưa chứng minh PAT: dừng/clear translations nếu hỗ trợ, PAT-ISP2, chỉ một overload S0/3/1.
- [ ] Luồng PC mới outside 198.51.100.2, ghi mất phiên/gián đoạn.
- [ ] Phục hồi link rồi SELECT-ISP1 và PAT-ISP1 theo thứ tự, kiểm tra lại.
- [ ] Local Preference, auto BGP/NAT failover, upstream tracking vẫn chưa đạt.

[Tên file và lệnh từng phase](merge/README.md). Lưu output thật tại evidence/3d/. Chỉ lưu startup/checkpoint sau phục hồi và kiểm tra; không ghi đè HQ baseline hoặc sửa hash để bỏ lỗi.
