# Bảng nối dây 3C — ĐỀ XUẤT, chưa xác nhận thực tế

Nguồn IP: context P6 mục 3/5/6; trạng thái mục 27. Mapping cổng và model là lựa chọn triển khai mới.
Sửa cổng trong planning/3cd_plan.json rồi sinh lại; không nối dây dựa trên số cổng suy đoán.

| Đầu A | Cổng A | IP A | Đầu B | Cổng B | IP B | Loại/subnet | Xác nhận |
|---|---|---|---|---|---|---|---|
| BR1-AS | FastEthernet0/2 | — | BR1-PC10 | FastEthernet0 | — | endpoint  VLAN10 | CHƯA |
| BR1-AS | FastEthernet0/3 | — | BR1-PC20 | FastEthernet0 | — | endpoint  VLAN20 | CHƯA |
| BR1-E | GigabitEthernet0/0 | 10.100.1.1 | BR1-CC | GigabitEthernet0/1 | 10.100.1.2 | routed 10.100.1.0/30 | CHƯA |
| BR1-CC | FastEthernet0/1 | — | BR1-AS | FastEthernet0/1 | — | trunk  VLAN10,20,60,80 | CHƯA |
| BR2-AS | FastEthernet0/2 | — | BR2-PC10 | FastEthernet0 | — | endpoint  VLAN10 | CHƯA |
| BR2-AS | FastEthernet0/3 | — | BR2-PC20 | FastEthernet0 | — | endpoint  VLAN20 | CHƯA |
| BR2-E | GigabitEthernet0/0 | 10.100.1.5 | BR2-CC | GigabitEthernet0/1 | 10.100.1.6 | routed 10.100.1.4/30 | CHƯA |
| BR2-CC | FastEthernet0/1 | — | BR2-AS | FastEthernet0/1 | — | trunk  VLAN10,20,60,80 | CHƯA |
| BR3-AS | FastEthernet0/2 | — | BR3-PC10 | FastEthernet0 | — | endpoint  VLAN10 | CHƯA |
| BR3-AS | FastEthernet0/3 | — | BR3-PC20 | FastEthernet0 | — | endpoint  VLAN20 | CHƯA |
| BR3-E | GigabitEthernet0/0 | 10.100.1.9 | BR3-CC | GigabitEthernet0/1 | 10.100.1.10 | routed 10.100.1.8/30 | CHƯA |
| BR3-CC | FastEthernet0/1 | — | BR3-AS | FastEthernet0/1 | — | trunk  VLAN10,20,60,80 | CHƯA |

/30 dùng mask 255.255.255.252. Ethernet dùng Auto/copper phù hợp; serial dùng Serial DCE với phía ISP làm DCE, xác minh show controllers trước clock rate.
Bảng là kế hoạch kết nối, không phải output CDP hoặc bằng chứng nối dây.
