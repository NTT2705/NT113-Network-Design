# IP tĩnh 6 PC đại diện — địa chỉ .10 là đề xuất mới

| PC | Switch/cổng đề xuất | VLAN | IP | Mask | Gateway |
|---|---|---:|---|---|---|
| BR1-PC10 | BR1-AS FastEthernet0/2 | 10 | 10.20.0.10 | 255.255.255.0 | 10.20.0.1 |
| BR1-PC20 | BR1-AS FastEthernet0/3 | 20 | 10.20.1.10 | 255.255.255.128 | 10.20.1.1 |
| BR2-PC10 | BR2-AS FastEthernet0/2 | 10 | 10.30.0.10 | 255.255.255.0 | 10.30.0.1 |
| BR2-PC20 | BR2-AS FastEthernet0/3 | 20 | 10.30.1.10 | 255.255.255.128 | 10.30.1.1 |
| BR3-PC10 | BR3-AS FastEthernet0/2 | 10 | 10.40.0.10 | 255.255.255.0 | 10.40.0.1 |
| BR3-PC20 | BR3-AS FastEthernet0/3 | 20 | 10.40.1.10 | 255.255.255.128 | 10.40.1.1 |

Nhập Desktop > IP Configuration > Static, DNS trống. CLI switch không tự cấp IP cho PC. Không dùng DHCP ở 3C.
