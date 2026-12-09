# Thiết bị và IP chi nhánh — đề xuất mô phỏng

Mỗi branch: 2911 + HWIC-2T (Edge), 3560-24PS (Collapsed Core), 2960-24TT (Access), 2 PC-PT. Tổng 15 thiết bị mới; không thay quy mô 200 người/5 Access mỗi chi nhánh trong thiết kế.

| Branch | Edge / Loopback0 | Collapsed Core / Loopback0 | Access | Khối IP |
|---|---|---|---|---|
| BR1 | BR1-E / 10.100.2.11/32 | BR1-CC / 10.100.2.12/32 | BR1-AS | 10.20.0.0/22 |
| BR2 | BR2-E / 10.100.2.21/32 | BR2-CC / 10.100.2.22/32 | BR2-AS | 10.30.0.0/22 |
| BR3 | BR3-E / 10.100.2.31/32 | BR3-CC / 10.100.2.32/32 | BR3-AS | 10.40.0.0/22 |

| Branch | VLAN | Subnet | Mask | Gateway SVI |
|---|---:|---|---|---|
| BR1 | 10 | 10.20.0.0/24 | 255.255.255.0 | 10.20.0.1 |
| BR1 | 20 | 10.20.1.0/25 | 255.255.255.128 | 10.20.1.1 |
| BR1 | 60 | 10.20.2.0/24 | 255.255.255.0 | 10.20.2.1 |
| BR1 | 80 | 10.20.1.128/26 | 255.255.255.192 | 10.20.1.129 |
| BR2 | 10 | 10.30.0.0/24 | 255.255.255.0 | 10.30.0.1 |
| BR2 | 20 | 10.30.1.0/25 | 255.255.255.128 | 10.30.1.1 |
| BR2 | 60 | 10.30.2.0/24 | 255.255.255.0 | 10.30.2.1 |
| BR2 | 80 | 10.30.1.128/26 | 255.255.255.192 | 10.30.1.129 |
| BR3 | 10 | 10.40.0.0/24 | 255.255.255.0 | 10.40.0.1 |
| BR3 | 20 | 10.40.1.0/25 | 255.255.255.128 | 10.40.1.1 |
| BR3 | 60 | 10.40.2.0/24 | 255.255.255.0 | 10.40.2.1 |
| BR3 | 80 | 10.40.1.128/26 | 255.255.255.192 | 10.40.1.129 |

Gateway là SVI trên một Collapsed Core; không HSRP. Access không có IP quản trị trong bộ này.
Chừa Fa0/4 trên mỗi Access cho IP Phone: chưa cấu hình/shutdown cổng này. 2960-24TT không cấp PoE; thêm adapter cho điện thoại hoặc chọn Access PoE phù hợp sau khi xác minh. VLAN60 đã có, chưa có thoại/DHCP/option150.
