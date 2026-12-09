# Bảng nối dây 3D — WAN ĐÃ NỐI; 5 CỔNG ISP DCE V.35 ĐÃ XÁC NHẬN; CORE LINK CHƯA XÁC NHẬN

Nguồn IP: context P6 mục 3/5/6; trạng thái mục 27. 6 router 2911 / 7 HWIC-2T và inventory Serial đã được người dùng xác nhận từ ảnh PT 8.2.2; Ethernet giữ nguyên kế hoạch.
Sửa cổng trong planning/3cd_plan.json rồi sinh lại; không nối dây dựa trên số cổng suy đoán.

| Đầu A | Cổng A | IP A | Đầu B | Cổng B | IP B | Loại/subnet | Xác nhận |
|---|---|---|---|---|---|---|---|
| HQ-E | GigabitEthernet0/0 | 10.100.0.37 | HQ-C1 | GigabitEthernet0/2 | 10.100.0.38 | routed 10.100.0.36/30 | CHƯA |
| HQ-E | GigabitEthernet0/1 | 10.100.0.41 | HQ-C2 | GigabitEthernet0/2 | 10.100.0.42 | routed 10.100.0.40/30 | CHƯA |
| HQ-E | Serial0/3/0 | 192.0.2.2 | ISP1 | Serial0/2/0 | 192.0.2.1 | wan 192.0.2.0/30 DCE V.35=ISP1 | Đã xác nhận |
| HQ-E | Serial0/3/1 | 198.51.100.2 | ISP2 | Serial0/3/0 | 198.51.100.1 | wan 198.51.100.0/30 DCE V.35=ISP2 | Đã xác nhận |
| BR1-E | Serial0/3/0 | 203.0.113.2 | ISP1 | Serial0/2/1 | 203.0.113.1 | wan 203.0.113.0/30 DCE V.35=ISP1 | Đã xác nhận |
| BR2-E | Serial0/3/0 | 203.0.113.6 | ISP1 | Serial0/3/0 | 203.0.113.5 | wan 203.0.113.4/30 DCE V.35=ISP1 | Đã xác nhận |
| BR3-E | Serial0/3/0 | 203.0.113.10 | ISP1 | Serial0/3/1 | 203.0.113.9 | wan 203.0.113.8/30 DCE V.35=ISP1 | Đã xác nhận |
| ISP1 | GigabitEthernet0/0 | 198.18.0.1 | ISP2 | GigabitEthernet0/0 | 198.18.0.2 | provider 198.18.0.0/30 | CHƯA |

/30 dùng mask 255.255.255.252. Ethernet dùng Auto/copper phù hợp; serial dùng Serial DCE với phía ISP làm DCE, xác minh show controllers trước clock rate.
Bảng là kế hoạch kết nối, không phải output CDP hoặc bằng chứng nối dây.

Người dùng xác nhận đã nối WAN và cả 5 cổng Serial ISP là DCE V.35; chưa có kết quả serial up/up hoặc BGP/PAT. Hai link Core vẫn giữ trạng thái riêng, không suy từ xác nhận WAN.
ISP1: HWIC slots 2,3; ISP2/HQ-E/BR1-E/BR2-E/BR3-E: slot 3. Mỗi branch chỉ dùng Serial0/3/0, chừa Serial0/3/1.
