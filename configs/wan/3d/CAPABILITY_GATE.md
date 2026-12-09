# Capability Gate — bằng chứng và lệnh còn phải thử

Người dùng thử trên Cisco 2911 / PT 8.2.2 trong PoC riêng. Trợ lý không tự chạy IOS.

| Hạng mục | Trạng thái |
|---|---|
| 6 Cisco 2911, 7 HWIC-2T, mapping mới | Đã xác nhận |
| Nối WAN; 5 Serial ISP DCE V.35 | Đã xác nhận, giữ clock phía ISP |
| router bgp 65000, neighbor 192.0.2.1 remote-as 65001 | CLI chấp nhận, chưa chứng minh Established |
| ip nat inside source list ? | Có ACL số/tên |
| ip nat inside source list 1 interface GigabitEthernet0/0 overload | **CLI chấp nhận đầy đủ, không báo lỗi — người dùng xác nhận bổ sung** |
| ip nat inside source ? | Có list/static |
| ip prefix-list, neighbor prefix-list/route-map, route-map, NAT route-map | **Không hỗ trợ**, đã bỏ khỏi bộ hiện hành |
| network 0.0.0.0 mask 0.0.0.0, no neighbor ... remote-as ... | Có dạng lệnh trong Help local; cần thử cả câu lệnh và kết quả |
| weight, distribute-list, filter-list, default-originate | Chưa xác minh; không dùng |
| ACL tên NAT_HQ/NAT_BRANCH + Serial0/3/0 overload | D3 đã dùng đúng phương án ACL/interface overload; biến thể cụ thể và translation từ PC còn cần kiểm tra khi import |
| clear ip nat translation * | Chưa xác minh |
| Default OSPF, PC PAT, chuyển peer/PAT thủ công | Chưa có bằng chứng runtime |

## Gate ngắn

1. D1: serial up/up, ping /30/inter-ISP, không suy kết quả từ DCE.
2. D2: ISP originate /0 từ static Null0 /0 AD254 bằng network/mask; HQ phải học /0 thật. Chỉ một neighbor HQ và không có network/redistribute.
3. Không có bộ lọc đã kiểm chứng: không bật hai peer HQ đồng thời. Nếu prefix ngoài /0 xuất hiện, dừng rà soát trạng thái cũ.
4. D3: cú pháp PAT interface overload bằng ACL đã được xác nhận với ACL số/GigabitEthernet. Giữ D3 hiện hành dùng ACL tên/Serial, kiểm tra parser, ACL/roles khi import. D4 tạo route cho PC, sau đó mới chứng minh translation. Không thay ACL extended có NAT exemption bằng ACL 1 chỉ để giống câu lệnh PoC.
5. BGP switch và PAT switch là hai thao tác riêng. Có gián đoạn, không giữ phiên.

Local Preference 200/100, dual-peer policy, auto BGP/NAT failover và upstream tracking vẫn chưa đạt. Profile thủ công không tương đương các yêu cầu đó; không mở rộng công nghệ trong lần cập nhật này.

Rà soát D3 hiện có: HQ dùng NAT_HQ, inside G0/0 và G0/1, outside Serial0/3/0–1 nhưng chỉ một overload qua Serial0/3/0; mỗi branch dùng NAT_BRANCH đúng khối /22, inside G0/0, overload Serial0/3/0. Các ACL giữ deny RFC1918 trước permit public. HQ-E-D3 và fallback ISP1 có cùng lệnh cấu hình. Không cần sinh lại cấu hình hoặc chạy lại toàn bộ validator cho cập nhật bằng chứng này; kết quả validator trước vẫn là log lịch sử.

Nguồn: [CLI Help của bản PT cài local](<D:/Cisco Packet Tracer 8.2.2/help/default/CLI_routerIOS.htm>) liệt kê network/mask và no neighbor remote-as. IOS thật có [neighbor distribute-list](https://www.cisco.com/c/en/us/td/docs/ios/iproute_bgp/command/reference/irg_book/irg_bgp3.html), nhưng không chứng minh PT hỗ trợ; không đưa vào bộ cơ sở. [Tên file/thứ tự thử](merge/README.md).
