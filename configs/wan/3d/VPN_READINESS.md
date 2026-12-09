# Underlay cho 3E — giữ quy hoạch, chưa cấu hình VPN

**Cập nhật 09/12/2026:** trạng thái mục 30 của context 3D v2 và [bộ E0/E1](../../vpn/3e/README.md) được ưu tiên. WAN/HQ integration/PAT runtime đã có kết quả; còn đối chiếu route /32 peer branch. Nội dung dưới giữ thiết kế và gate lịch sử, không phải trạng thái nghiệm thu hiện tại. Yêu cầu mới cho phép khảo sát IKEv1/crypto map và GRE over IPsec nếu PT thiếu IKEv2/VTI; chưa chọn fallback, không thay IPsec bằng GRE không mã hóa.

Giữ Hub-and-Spoke VTI/IKEv2 và hai tunnel logic/branch. Không đổi sang GRE/IKEv1. HQ public 192.0.2.2 trên S0/3/0 và 198.51.100.2 trên S0/3/1. Branch public 203.0.113.2/.6/.10 trên S0/3/0; S0/3/1 branch để trống. Topology/IP/ASN giữ nguyên.

| Branch | Chính | Phụ | IP trong mỗi /30 | Cost |
|---|---|---|---|---|
| BR1 | 10.100.3.0/30 | 10.100.3.4/30 | HQ +1, branch +2 | 10/100 |
| BR2 | 10.100.3.8/30 | 10.100.3.12/30 | HQ +1, branch +2 | 10/100 |
| BR3 | 10.100.3.16/30 | 10.100.3.20/30 | HQ +1, branch +2 | 10/100 |

## Phần giữ lại trong 3D cơ bản

- Routes public giữa ISP1/ISP2 giữ nguyên D1. Branch có /32 tới cả hai HQ peer qua WAN/next-hop cục bộ và Null0 dự phòng, không resolve peer qua tunnel tương lai.
- HQ nhận default BGP từ một ISP được chọn; đổi thủ công sang ISP2. Routes trả về public branch qua provider. Cả hai địa chỉ public HQ vẫn tồn tại khi link up dù chỉ một phiên BGP.
- ACL NAT miễn trừ đích RFC1918/site/VPN, gồm pool dự trữ 10.50.0.0/24. Không quảng bá private sang ISP, không dùng ISP private routes để giả lập VPN.
- OSPF Area0 riêng, 3D không tạo IPsec/tunnel. Private discard không thay tunnel; trước 3E không kỳ vọng private inter-site ping đạt.

## Giới hạn

BGP và PAT đổi thủ công, không Local Preference/route-map NAT. PAT translations không chứng minh IPsec mã hóa hoặc tunnel hội tụ.

Global routing chọn egress theo đích. Hai tunnel cùng đích branch với hai source HQ chưa được bảo đảm đi đúng hai ISP đồng thời; ping chọn WAN2 source không chứng minh egress ISP2. Một neighbor BGP active không giải quyết điều này. Profile cung cấp underlay để thử IPsec sau này, **chưa chứng minh dual-tunnel tự động đúng yêu cầu**.

Trước 3E cần xác minh IKEv2/VTI/IPsec profile và tách underlay từng ISP, ví dụ front-door VRF trên nền tảng hỗ trợ. Không tự ghép VRF vào profile global hoặc đổi công nghệ. Nếu PT thiếu, ghi yêu cầu chưa đạt và quyết định nền tảng riêng ngoài lần cập nhật này.

## Gate bàn giao

- [ ] D1 public links/routes đạt thực tế, không suy từ DCE.
- [ ] D2 default thật; chuyển peer thủ công thành công, chỉ một peer HQ.
- [ ] Public peers reachable hai chiều với source WAN, thử cả khi chọn ISP1 và ISP2.
- [ ] PAT PC/exemption đạt; chuyển overload thủ công không giữ phiên.
- [ ] Xác minh IPsec và packet path từng ISP trước tạo tunnel; VPN/SSL VPN/MFA và auto failover chưa được kiểm thử.

23 route walks chỉ kiểm tra next-hop tĩnh và giả định người vận hành đã chọn BGP peer đúng. Ca secondary không mô phỏng tự động failover, hội tụ BGP hay outer lookup IPsec.
