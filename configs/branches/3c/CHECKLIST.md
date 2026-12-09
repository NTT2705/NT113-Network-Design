# Checklist 3C — ngắn, ghi kết quả thật

Mỗi branch chỉ cần bộ ca đại diện bên dưới ở baseline. Kết quả ban đầu: **CHƯA CHẠY** cho cả BR1/BR2/BR3.

| Ca | Nguồn → đích | BR1 | BR2 | BR3 |
|---|---|---|---|---|
| 1–2 | Mỗi PC → gateway của nó | Chưa chạy | Chưa chạy | Chưa chạy |
| 3–4 | PC10 ↔ PC20, hai chiều | Chưa chạy | Chưa chạy | Chưa chạy |
| 5–6 | Mỗi PC → loopback Edge | Chưa chạy | Chưa chạy | Chưa chạy |
| 7–8 | Edge → từng PC | Chưa chạy | Chưa chạy | Chưa chạy |

- [ ] Model/cổng khớp bảng đề xuất đã được xác nhận; đủ 4 link/branch.
- [ ] /30 up/up; VLAN10/20/60/80 active; trunk đúng allowed list; endpoint đúng VLAN.
- [ ] 1 neighbor FULL trên mỗi Edge/CC; đúng router ID; không neighbor trên SVI.
- [ ] Edge học 4 subnet VLAN; CC học loopback Edge; không default route ở 3C.
- [ ] Tám ca/branch thành công sau ổn định; ghi lần đầu và retry nếu có ARP/STP delay.
- [ ] Không tuyên bố thử thoại/management traffic vì chưa có endpoint tương ứng.
- [ ] Lưu startup-config trên 9 thiết bị mạng mới; Save As checkpoint 3C, giữ HQ baseline.

Lưu CLI thật ở `evidence/3c/BR1/`, `BR2/`, `BR3/` do người dùng tạo khi chạy. Chưa tạo log giả. Ping trực tiếp /30 hai chiều khi chẩn đoán lỗi, không cần lặp full-mesh HQ 49 ca ở mỗi branch. Ping branch ↔ HQ và branch ↔ branch chỉ bắt đầu khi VPN 3E sẵn sàng; 3D public underlay/NAT không thay thế VPN.
