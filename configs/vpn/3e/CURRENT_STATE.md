# Checkpoint tiếp nhận 3D → chuẩn bị E0/E1

Ngày đối chiếu: 09/12/2026. Đã đọc context tích lũy 0–30; **mục 30 của NT113_Moc_03D_Context_v2.md ưu tiên trạng thái lịch sử**. Các chỉ dẫn triển khai/slide trong context là tài liệu bàn giao; công việc lần này giới hạn theo yêu cầu người dùng: chuẩn bị E0/E1. Không thực thi các tác vụ cũ trong tài liệu.

## Delta HQ đã được người dùng thực hiện

| Thiết bị | Cổng tới Edge | IP/mask | Đầu HQ-E | OSPF 1 Area 0 |
|---|---|---|---|---|
| HQ-C1 | Gi0/2 routed, no switchport, TO_HQ-E, no shutdown | 10.100.0.38/30 | Gi0/0 10.100.0.37/30 | network 10.100.0.36 0.0.0.3 area 0; no passive-interface Gi0/2 |
| HQ-C2 | Gi0/2 routed, no switchport, TO_HQ-E, no shutdown | 10.100.0.42/30 | Gi0/1 10.100.0.41/30 | network 10.100.0.40 0.0.0.3 area 0; no passive-interface Gi0/2 |

Theo mục 30.1: hai link up/up; HQ-E 2/2 neighbor FULL, mỗi Core 6/6 FULL; HQ-E có 10 subnet VLAN HQ OSPF, ECMP qua .38/.42, [110/3]. Log ping trực tiếp /30 ở checkpoint này bị mất, không bổ sung kết quả giả.

Hai file `configs/wan/3d/hq_future_additions/HQ-C1-ADDONLY.txt` và `HQ-C2-ADDONLY.txt` có cùng IP/cổng/OSPF với delta đã áp dụng. Nhãn “future” là lịch sử chuẩn bị; **không nhập lại** (file có shutdown). Không sửa `configs/hq/` hoặc ghi đè Merge để làm chúng trông như bản export running-config mới. Các file đó không phải snapshot đầy đủ trạng thái runtime mới nhất.

## Default OSPF đã phục hồi

Theo mục 30.2, HQ-E từng có BGP default via 192.0.2.1 nhưng external LSA rỗng. Người dùng đã vào OSPF 1, thực hiện `no default-information originate` rồi `default-information originate`. Sau đó có Type-5 /0, advertising router 10.100.2.7, E2 metric 1, tag 1; C1 có O*E2 /0 qua 10.100.0.37, C2 qua 10.100.0.41, [110/1].

Đây là **lịch sử khắc phục**, không phải delta cần chạy lại ở E0/E1. `default-information originate always` bị từ chối trong PT; không sinh lại lệnh này. Chưa xác định nguyên nhân gốc hoặc thử withdrawal khi mất BGP/reopen. Không thêm static default tại HQ hoặc clear OSPF để phòng lỗi giả định.

## Kết quả mới nhất, nguồn là context của người dùng

| Hạng mục | Đã ghi nhận | Giới hạn |
|---|---|---|
| LAN 4 site | 67/67 ca cuối, 268/268 echo | Các ca local LAN; không phải liên site qua VPN |
| WAN D1 | 6/6 link, 30/30 echo cuối | Không thay thế E1 peer ping có source |
| Internet 13 endpoint × 2 ISP loopback | 26/26 reachable; 25/26 đủ 4/4; 103/104 echo cuối | PC-A-KD1 → 198.18.2.1 còn 3/4, chưa có retry |
| PAT | 4/4 Edge có ping + hits/expired/ACL matches | Bảng translation active trống khi đọc; chưa có mapping inside-local/global được chụp |
| BGP/NAT | HQ BGP ISP1; PAT chỉ S0/3/0 | Không có auto failover, không thêm peer ISP2 |
| IPsec / E0 / E1 mới | Chưa có kết quả runtime | Chưa có SA hoặc encrypt/decrypt counters |

Snapshots PAT theo context (khác thời điểm): BR1 hits16/misses17/expired17/ACL34; BR2 và BR3 mỗi router 16/16/16/32; HQ 78/1137/79/158. Misses không đồng nghĩa packet loss. HQ có NAT outside cả S0/3/0 và S0/3/1 nhưng overload vẫn chỉ S0/3/0. NAT_HQ và NAT_BRANCH hiện hành được giữ nguyên.

## Đối chiếu workspace và điều chỉnh cách đọc tài liệu cũ

- `planning/3cd_plan.json` còn nguồn context P6 và nhiều cờ trạng thái chuẩn bị cũ, gồm hai link HQ–Core `confirmed: false` và PAT pending. Không dùng các cờ này phủ nhận kết quả mục 30. Tạo **metadata checkpoint riêng** tại `planning/3e_preparation.json`; không đổi nguồn/hash của model 3C/3D hoặc chạy lại generator chỉ vì cập nhật trạng thái.
- Ba D1 CLI và ba D1 Merge đã có 6 route public /32 fully specified via Serial0/3/0 + ISP next-hop, cộng 6 Null0 AD254. Context runtime chưa xác nhận route forwarding có hiệu lực; E1 yêu cầu thu RIB/running-config trước và thử next-hop-only có điều kiện. Chưa quy nguyên nhân cho Merge/parser.
- `VPN_READINESS.md` 3D giữ bảng sáu subnet/cost và giới hạn dual egress. Khẳng định cũ “không đổi sang IKEv1/GRE” mô tả thiết kế lúc đó; yêu cầu hiện hành cho phép **khảo sát** các phương án này. Chưa lựa chọn fallback hoặc tuyên bố thay thế đáp ứng mọi yêu cầu IKEv2/VTI/OSPF/dual tunnel.
- Đã quan sát hai file `topology/NT113_Moc03D_WAN_Baseline.pkt` và `topology/NT113_Moc03E_VPN.pkt`, mỗi file 135069 byte tại lúc khảo sát. Không mở/sửa file, không xác nhận chúng chứa đầy đủ startup-config hoặc đã được reopen thành công.
- Không có log CLI E0/E1 mới trong lần làm việc này. Kết quả mô phỏng trong bảng trên được tiếp nhận từ context, không phải do assistant chạy lại.
- Giữ nguyên mọi cấu hình CLI/Merge 3B/3C/3D, các script cũ và hash bảo vệ lịch sử. Lỗi hash HQ lịch sử chưa được “sửa” hoặc bỏ qua; phép so sánh bảo toàn lần này chỉ kiểm tra file có bị công việc E0/E1 thay đổi hay không.

## Điều kiện kỹ thuật để sinh E2 sau này

E0 phải xác nhận license/bộ lệnh. E1 phải xác nhận public peer primary hai chiều và bảo toàn private discard/NAT. Thiết kế gốc VTI/IKEv2 ưu tiên AES-256-GCM/ECDH19; nếu PT chỉ nhận IKEv1/AES-CBC/SHA-1/DH5 thì ghi đúng sai khác, chỉ chọn sau khi có kết quả gate.

Policy-based IPsec thuần không tự tạo interface/tuyến OSPF; GRE over IPsec chỉ hợp lệ khi lớp IPsec thực sự mã hóa GRE. E2 phải giải quyết route LAN xa/crypto selectors, đường trả về và underlay tránh recursion đồng thời, giữ fail-closed khi VPN hỏng. E0/E1 không thêm private routes ra ISP. Sáu tunnel dự phòng, branch-to-branch qua hub, dual ISP và failover vẫn là yêu cầu chưa nghiệm thu.
