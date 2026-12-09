# NT113 — bắt đầu triển khai 3C, chuẩn bị offline 3D

**Trạng thái mới 09/12/2026:** đã qua triển khai LAN/WAN cơ bản; hiện chỉ chuẩn bị [Mốc 3E E0/E1](vpn/3e/README.md). [Checkpoint mục 30 và đối chiếu workspace](vpn/3e/CURRENT_STATE.md) ưu tiên các trạng thái “chưa triển khai/chưa kiểm chứng” cũ bên dưới. Không sinh lại 3C/3D hoặc nhập lại delta Core đã áp dụng.

**Cập nhật Merge:** bắt đầu tại [README Merge 3C](branches/3c/merge/README.md) (9 thiết bị, gồm thử BR1-CC/BR1-AS) và [README Merge 3D](wan/3d/merge/README.md) (20 file theo phase/gate). Router 2911 BR1-E C1/C2 đã được người dùng xác nhận import thành công; switch/WAN Merge chưa được kiểm chứng. Bộ CLI bên dưới giữ nguyên làm dự phòng. Xuất thêm Merge bằng `python -B scripts/generate_3cd.py --format merge`; xem kết quả mới tại [validate_3cd_merge.txt](../evidence/validate_3cd_merge.txt), gồm cả cảnh báo bảo vệ hash lịch sử. Dừng hướng tự động hóa GUI.

Nguồn hiện hành: [Context P6, mục 27](../context/NT113_Moc_03B_Context_P6.md), ngày 03/12/2026. HQ baseline 49/49 ca ICMP cuối là kết quả đã được báo trong context; không chạy lại ở bước chuẩn bị này. HQ failover vẫn chưa kiểm thử. Giữ nguyên toàn bộ `configs/hq/` và các file `.pkt`/Word.

| Mở trước | Nội dung |
|---|---|
| [README 3C](branches/3c/README.md) | Dựng 3 branch × 5 thiết bị, dùng chung một mẫu, paste 9 config |
| [Bảng nối dây 3C](branches/3c/port_map.md) | 12 link đề xuất, xác nhận cổng trước paste |
| [Bảng IP PC](branches/3c/endpoint_ip.md) | 6 PC tĩnh, mask và gateway; không DHCP |
| [Checklist 3C](branches/3c/CHECKLIST.md) | 8 ca ping đại diện/branch và kiểm tra OSPF/VLAN |
| [README 3D](wan/3d/README.md) | 3 router HQ/ISP mới, 8 link WAN/Core, 11 config/delta riêng |
| [Capability gate 3D](wan/3d/CAPABILITY_GATE.md) | Kiểm tra 2911/HWIC-2T, BGP policy, NAT và giới hạn PT |
| [Checklist 3D](wan/3d/CHECKLIST.md) | Underlay, BGP, PAT, default và failover link HQ |
| [Điều kiện VPN sau này](wan/3d/VPN_READINESS.md) | Dự trữ 6 tunnel; vấn đề VRF/egress hai ISP chưa kiểm chứng |

**Mọi cổng mới hiện là đề xuất, chưa phải CDP thực tế.** Dựng/xác nhận mapping theo bảng rồi dùng file phù hợp, hoặc sửa `ap`/`bp` trong [planning/3cd_plan.json](../planning/3cd_plan.json) và sinh lại. Chỉ đặt `confirmed: true` sau khi đã xác nhận link đó. Không cần người dùng tự thay x=20/30/40 trong hàng trăm dòng IOS.

```powershell
python -B scripts/generate_3cd.py --stage 3c --overwrite
python -B scripts/generate_3cd.py --stage 3d --overwrite
python -B scripts/validate_3cd.py --self-test
```

Scripts dùng thư viện chuẩn Python; thêm ba module mở rộng riêng, không sửa workflow HQ cũ. Generator sinh 9 file branch, 11 file WAN/delta, 1 fallback PAT một ISP có giới hạn, 21 file show/ping và 4 bảng. README/checklist/capability là hướng dẫn riêng; không bị generator ghi đè.

Kết quả offline thực tế: xem [validate_3cd.txt](../evidence/validate_3cd.txt). Validator kiểm tra subnet/IP/cổng, cấu hình OSPF/BGP/NAT, routes underlay theo giả định và hash bảo vệ HQ. PASS không chứng minh IOS parser, session BGP/NAT hay ping trong Packet Tracer.

Hai delta Core ở `wan/3d/hq_future_additions/` chỉ là chuẩn bị cho tích hợp tương lai; chưa được áp dụng và không thay file cấu hình HQ cũ. Bản cơ sở WAN dùng 2 Ethernet + 2 serial tại HQ-E để đủ 4 L3 interface, không mô phỏng băng thông sản xuất. Profile PAT một ISP không thay thế yêu cầu dual-ISP; default RIB không thay thế giám sát upstream; 3D không phải VPN.
