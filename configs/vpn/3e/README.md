# Mốc 3E — chuẩn bị E0/E1, chờ CLI thực tế

Nguồn trạng thái: [context 3D v2, mục 30](../../../context/NT113_Moc_03D_Context_v2.md), ngày 09/12/2026. Hub-and-Spoke, HQ là hub; giữ nguyên topology/IP/ASN và NAT exemption. Bộ này **chưa triển khai VPN**, chưa chọn thay thế IKEv2/VTI và chưa có kết quả E0/E1 runtime.

## Bắt đầu ngay

1. Trên **file PoC riêng**, dùng Cisco 2911/PT 8.2.2, làm [E0/CAPABILITY_GATE.md](E0/CAPABILITY_GATE.md). Bắt đầu bằng `show version`, kiểm tra license rồi thử từng nhóm lệnh. Không paste cả tài liệu, không Merge các dòng có `?`.
2. Trên bản làm việc 3E, đọc [E1/UNDERLAY.md](E1/UNDERLAY.md). Thu running-config và route tới hai HQ peer trên BR1-E trước. Nếu /32 đang chọn Null0 và next-hop ISP1 reachable, thử delta **BR1-E trước**, kiểm tra rồi mới làm tương tự BR2/BR3.
3. Gửi output E0, route/ping E1 của BR1-E và HQ-E. Dừng trước E2; chỉ sinh VPN HQ–BR1 khi đã biết bộ lệnh thực tế.

Workspace hiện có `topology/NT113_Moc03D_WAN_Baseline.pkt` và `topology/NT113_Moc03E_VPN.pkt`; chỉ xác nhận chúng tồn tại, chưa mở hoặc xác nhận startup/running-config bên trong. Người vận hành kiểm tra đúng bản làm việc trước khi nhập lệnh. Không dùng bản baseline để thử license/reload.

## Phase và điều kiện chuyển bước

| Phase | Công việc | Trạng thái / điều kiện |
|---|---|---|
| E0 | License; IKEv2/VTI; IKEv1/crypto map; GRE + IPsec | Đã chuẩn bị lệnh; chờ output CLI PoC. Lệnh được nhận chưa chứng minh mã hóa |
| E1 | Route public tới peer, ping hai chiều có source WAN, giữ private discard/NAT | Đã chuẩn bị kiểm tra và 3 delta route có điều kiện; chưa áp dụng |
| E2 | VPN HQ–BR1 mẫu | Chưa sinh. Chọn công nghệ sau E0; cần E1 primary đạt và bằng chứng IPsec SA/counters |
| E3 | Mở rộng BR2/BR3 | Chưa sinh. Chỉ sau VPN BR1 thực sự hoạt động |
| E4 | Liên site, SA, encrypt/decrypt, hồi quy Internet/NAT | Chưa chạy. Không dùng ping GRE đơn thuần để xác nhận IPsec |

## File cần dùng

| File | Mục đích |
|---|---|
| [E0/CAPABILITY_GATE.md](E0/CAPABILITY_GATE.md) | Lệnh thử theo mode, license có điều kiện, mẫu ghi kết quả và nguồn tham khảo |
| [E1/UNDERLAY.md](E1/UNDERLAY.md) | Port/IP peer hiện hành, phân tích Null0, kiểm tra/rollback, checklist |
| [E1/BR1-E-PEER-ROUTES-CLI.txt](E1/BR1-E-PEER-ROUTES-CLI.txt) | Chỉ thêm 2 route public /32 qua 203.0.113.1 khi cần |
| [E1/BR2-E-PEER-ROUTES-CLI.txt](E1/BR2-E-PEER-ROUTES-CLI.txt) | Tương tự qua 203.0.113.5; làm sau BR1 |
| [E1/BR3-E-PEER-ROUTES-CLI.txt](E1/BR3-E-PEER-ROUTES-CLI.txt) | Tương tự qua 203.0.113.9; làm sau BR1 |
| [CURRENT_STATE.md](CURRENT_STATE.md) | Đối chiếu context với workspace; delta Core đã triển khai, OSPF default, kết quả và giới hạn |
| [planning/3e_preparation.json](../../../planning/3e_preparation.json) | Metadata E0/E1 và checkpoint runtime theo context; không thay model sinh 3C/3D |

Các file `*-CLI.txt` dùng từ privileged EXEC `#`, **không phải file Running Config Merge**. Chọn CLI cho delta hai dòng để thấy trực tiếp lỗi parser và kết quả route; không nhập lại D1 vì D1 có shutdown/interface và các cấu hình đã chạy. Toàn bộ file CLI/Merge 3B–3D giữ nguyên.

## Hướng kỹ thuật cần chốt sau E0

Help cục bộ có IKEv1/crypto map và GRE; không thấy IKEv2/VTI/IPsec profile trong hai bảng lệnh router đã khảo sát. Vì thế IKEv1/crypto map là ứng viên thực dụng để kiểm chứng, **chưa phải phương án đã chọn hoặc đã chạy**. Nếu cần OSPF overlay theo thiết kế, phải kiểm chứng VTI hoặc GRE **được IPsec bảo vệ**. Policy-based IPsec thuần cần route/crypto ACL phù hợp, không mặc định mang được OSPF multicast.

Giữ sáu subnet tunnel dự trữ và cost 10/100 trong model cũ; E0/E1 không cấp IP tunnel. Dual-ISP/dual-tunnel và failover chưa được chứng minh. Ping có source HQ WAN2 không chứng minh gói đi ra ISP2: global routing vẫn chọn egress theo đích. Không bật thêm BGP peer, đổi PAT hoặc thêm VRF trong lần chuẩn bị này.

## Bằng chứng cần gửi trước E2

- `show version`, license nếu hỗ trợ; output các nhóm lệnh E0, gồm lỗi và dấu `^`.
- BR1-E: running-config, `show ip route`, lookup hai HQ peer trước/sau; HQ-E: route trả về BR1; ping hai chiều có ghi source, số gói và retry.
- `show ip nat statistics`, `show access-lists` trước/sau hồi quy và ping từ PC theo E1. Không reset counters để tạo bằng chứng.
- Kết quả retry PC-A-KD1 → 198.18.2.1: hiện context vẫn là 3/4. Không tự đổi tổng 103/104 thành 104/104.

Chỉ thực hiện kiểm tra tĩnh hẹp cho bộ E0/E1; không chạy lại toàn validator 3D, không sửa hash bảo vệ cũ. Báo cáo: [3e_preparation_check.txt](../../../evidence/3e_preparation_check.txt).
