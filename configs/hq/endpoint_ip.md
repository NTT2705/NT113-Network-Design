# Bảng IP tĩnh endpoint — Mốc 3B

Nguồn: NT113_Moc_03B_Context_v2.md mục 16.3 và 23. Bảy cổng đã xác minh qua ảnh image(20261202-082605).webp theo context; chưa kiểm thử IOS/ping.

| Endpoint | Switch | Cổng đã xác minh | VLAN | IPv4 | Prefix | Subnet mask | Default gateway |
|---|---|---|---:|---|---:|---|---|
| PC-A-KD1 | HQ-AA1 | Fa0/3 | 10 | 10.10.0.10 | /23 | 255.255.254.0 | 10.10.0.1 |
| PC-A-KD2 | HQ-AA1 | Fa0/4 | 10 | 10.10.0.11 | /23 | 255.255.254.0 | 10.10.0.1 |
| PC-A-TC | HQ-AA1 | Fa0/5 | 20 | 10.10.2.10 | /23 | 255.255.254.0 | 10.10.2.1 |
| SRV-HQ | HQ-AA1 | Fa0/6 | 70 | 10.10.16.10 | /24 | 255.255.255.0 | 10.10.16.1 |
| PC-B-VH | HQ-AB1 | Fa0/3 | 30 | 10.10.4.10 | /23 | 255.255.254.0 | 10.10.4.1 |
| PC-B-IT | HQ-AB1 | Fa0/4 | 40 | 10.10.6.10 | /24 | 255.255.255.0 | 10.10.6.1 |
| PC-B-NS | HQ-AB1 | Fa0/5 | 50 | 10.10.7.10 | /24 | 255.255.255.0 | 10.10.7.1 |

Đầu xa của cả bảy endpoint: Fa0. Nhập ở Desktop > IP Configuration > Static sau khi paste P6 đúng Access switch.
DNS để trống ở 3B; kiểm tra bằng địa chỉ IP. SRV-HQ chỉ dùng 10.10.16.10, chưa triển khai các dịch vụ khác.
Chưa có endpoint Voice/Management; chưa cấu hình IP quản trị trên hai Access.
Không gán .11–.14 của VLAN 70 cho server mới trong mốc này; đây là địa chỉ dịch vụ dự trữ trong thiết kế.
