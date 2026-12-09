# NT113 – Context tích lũy Mốc 0–3D (WAN tích hợp HQ và Internet bốn địa điểm)

**Cập nhật:** 09/12/2026, 22:14 ICT. Context độc lập cho Claude và Codex. **Mục 30 là trạng thái hiện hành, ưu tiên hơn mọi trạng thái/checklist lịch sử.** LAN bốn site đạt 67/67 ca cuối (268/268 ICMP); WAN underlay 6/6 link, 30/30 ICMP cuối. HQ Edge đã nối cả hai Core, học 10 VLAN qua ECMP và phân phối default BGP ISP1 vào OSPF. Cả 13 endpoint của bốn site truy cập được hai loopback ISP giả lập: 26/26 ca có phản hồi, 25/26 ca đạt 4/4, 103/104 gói ở lượt cuối có bằng chứng; còn KD1→ISP2 cần retry. PAT runtime có bằng chứng tại 4/4 Edge qua ping và counters; chưa bắt được translation đang active. Dual-ISP BGP/PAT failover chưa đạt; chưa triển khai VPN/2FA/thoại và chưa thử failover. Giữ backup, không Git, không tự sửa .pkt/Word, không bịa kiểm thử.

## Phạm vi đề bài gốc

Thiết kế hệ thống mạng doanh nghiệp HQ và 3 chi nhánh, 2.000 nhân viên. HQ ba lớp; chi nhánh Collapsed Core; IPsec Hub-and-Spoke hoặc DMVPN; SSL VPN client-to-site với 2FA/OTP cho 100 người; OSPF nội bộ và BGP đa ISP tại HQ; Voice VLAN, PoE và IP-PBX tập trung. Thiết kế chọn Hub-and-Spoke VTI/IKEv2, hai ISP tại HQ; mọi thay đổi do giới hạn simulator phải được ghi nhận rõ, không tự coi là đáp ứng đề.

---

## Context kế thừa Mốc 2

**Nguồn chuẩn:** `24521554_NguyenTanTai_DraftReport.docx` (bản người dùng đã tự định dạng), Chương 3–5, trọng tâm Chương 4 (trang 8–14).

**Trạng thái tại cuối Mốc 2 (vẫn đúng tại thời điểm bắt đầu 3A):** Hoàn thành phương án thiết kế trên giấy. Chưa dựng Packet Tracer, chưa cấu hình thiết bị, chưa có kết quả kiểm thử. File này là ghi chú kỹ thuật và tài liệu bàn giao sang Mốc 3; không thay thế hay chỉnh sửa báo cáo Word.

## 1. Mục tiêu và kiến trúc đã chốt

- HQ: 1.400 nhân viên, 700/khu A và B; LAN ba lớp.
- Branch 1–3: 200 nhân viên mỗi nơi; Collapsed Core + Access.
- 100 người làm việc từ xa thuộc tổng 2.000 nhân viên (giả định).
- Máy chủ, DNS, IP-PBX, AAA/MFA và điểm kết thúc VPN từ xa đặt tại HQ; DHCP chi nhánh đặt cục bộ.
- Hai ISP tại HQ, ISP 1 chính, ISP 2 dự phòng; mỗi chi nhánh một ISP.
- Hub-and-Spoke IPsec route-based (VTI/IKEv2), không dùng DMVPN trong phương án hiện tại.

## 2. Thiết bị và năng lực cổng (mục 4.1)

| Thiết bị | HQ | Mỗi chi nhánh | Tổng | Vai trò |
|---|---:|---:|---:|---|
| Core L3 Switch | 2 | 0 | 2 | OSPF, backbone 10/25 Gb/s |
| Distribution L3 Switch | 4 | 0 | 4 | SVI, HSRP, ACL, Rapid PVST+, OSPF |
| Collapsed Core L3 Switch | 0 | 1 | 3 | SVI, ACL, OSPF |
| Access Switch 48 cổng PoE+ | 36 | 5 | 51 | PC/IP Phone, trunk, uplink 10 Gb/s |
| WAN Edge | 1 | 1 | 4 | IPsec/VTI/IKEv2, OSPF; HQ thêm eBGP |
| IP Phone | 1.400 | 200 | 2.000 | PoE, Voice VLAN, SIP, cổng PC |

Giả định PC kết nối qua cổng PC trên IP Phone, nên một vị trí làm việc dùng một cổng Access Switch. Không giả định hai thiết bị cần hai cổng switch riêng.

- HQ: làm tròn lên (700 × 1,2) / 48 = 18 switch/khu, 36 tổng cộng.
- Chi nhánh: (200 × 1,2) / 48 = 5 switch/chi nhánh.
- Tổng 51 switch, 2.448 cổng đầu cuối; uplink tính riêng.
- PoE: dự kiến 48 × 15 W = 720 W/switch nếu mỗi điện thoại cần tối đa 15 W tại cổng. Phải kiểm tra ngân sách nguồn thực tế.
- HQ có chức năng NAT, firewall và SSL VPN; có thể tích hợp hoặc dùng thiết bị chuyên dụng nếu nền tảng hỗ trợ. Chưa chọn model cụ thể.
- Băng thông đề xuất: Access–Distribution 10 Gb/s; Core–Distribution 10/25 Gb/s; mỗi Distribution HQ cần ít nhất 18 cổng uplink Access, hai cổng Core và cổng liên kết ngang.

## 3. VLAN và IP (tham chiếu mục 3.5–3.6)

| Địa điểm | Khối địa chỉ |
|---|---|
| HQ | 10.10.0.0/19 |
| Branch 1 | 10.20.0.0/22 |
| Branch 2 | 10.30.0.0/22 |
| Branch 3 | 10.40.0.0/22 |
| VPN từ xa | 10.50.0.0/24 |
| Hạ tầng định tuyến | 10.100.0.0/16 |

### HQ

| VLAN | Mục đích | Subnet | Gateway HSRP | Active/Root |
|---:|---|---|---|---|
| 10 | Kinh doanh A | 10.10.0.0/23 | 10.10.0.1 | D-A1 |
| 20 | Tài chính – HC A | 10.10.2.0/23 | 10.10.2.1 | D-A2 |
| 30 | Vận hành B | 10.10.4.0/23 | 10.10.4.1 | D-B1 |
| 40 | IT B | 10.10.6.0/24 | 10.10.6.1 | D-B2 |
| 50 | Quản lý – NS B | 10.10.7.0/24 | 10.10.7.1 | D-B2 |
| 60 | Voice A | 10.10.8.0/22 | 10.10.8.1 | D-A1 |
| 61 | Voice B | 10.10.12.0/22 | 10.10.12.1 | D-B1 |
| 70 | Máy chủ A | 10.10.16.0/24 | 10.10.16.1 | D-A1 |
| 80 | Quản trị A | 10.10.17.0/24 | 10.10.17.1 | D-A2 |
| 81 | Quản trị B | 10.10.18.0/24 | 10.10.18.1 | D-B2 |

Gateway ảo là host thứ nhất; hai SVI vật lý dùng host thứ hai và thứ ba.

### Chi nhánh

Thay x = 20, 30, 40 tương ứng Branch 1, 2, 3. VLAN ID giống nhau giữa các địa điểm nhưng mạng IP khác nhau.

| VLAN | Mục đích | Subnet | Gateway trên Collapsed Core |
|---:|---|---|---|
| 10 | Kinh doanh – VH | 10.x.0.0/24 | 10.x.0.1 |
| 20 | Hành chính – HT | 10.x.1.0/25 | 10.x.1.1 |
| 60 | Voice | 10.x.2.0/24 | 10.x.2.1 |
| 80 | Quản trị | 10.x.1.128/26 | 10.x.1.129 |

## 4. Dự phòng LAN (mục 4.2)

Vấn đề: có hai đường kết nối và hai gateway nhưng cần cơ chế phối hợp, nếu không có thể tạo vòng lặp L2 hoặc mất đường đi.

- **HSRP:** hai Distribution cùng cung cấp IP gateway ảo. Một Active, một Standby. Priority dự kiến 110/100, preempt có độ trễ. Theo dõi khả năng đi lên Core; không chuyển gateway chỉ vì mất một uplink trong khi uplink khác còn tốt. Cần xác minh cơ chế tracking cụ thể lúc triển khai.
- **Rapid PVST+:** STP tính cây không vòng lặp cho từng VLAN, ưu tiên Root Primary cùng thiết bị HSRP Active; thiết bị còn lại làm Root Secondary. Đường dự phòng có thể chuyển tiếp khi đường đang dùng bị mất.
- **PortFast/BPDU Guard:** dành cho cổng đầu cuối phù hợp, không tùy tiện bật trên uplink.
- **Trunk 802.1Q:** một đường vật lý mang nhiều VLAN; chỉ cho phép VLAN cần thiết.
- **LACP:** gộp các liên kết giữa cùng cặp thiết bị. Không gộp hai uplink Access nối tới hai Distribution độc lập thành một EtherChannel trong kiến trúc hiện tại.
- Core–Distribution dùng L3/OSPF; không kéo VLAN người dùng xuyên qua Core.
- Giới hạn: HQ còn WAN Edge đơn, Access Switch đơn và dịch vụ đơn lẻ; chi nhánh còn Collapsed Core và Edge đơn. Không phải thiết kế zero-SPOF.

## 5. OSPF – tìm đường nội bộ (mục 4.3)

OSPF cho các thiết bị L3 trao đổi thông tin mạng, tự tính đường dựa trên cost, thay vì cấu hình route tĩnh cho mọi subnet.

- OSPFv2, một Area 0, không chạy trực tiếp trên Internet công cộng.
- Core, Distribution, WAN Edge, Collapsed Core tham gia OSPF; thiết lập láng giềng trên liên kết L3/tunnel được phép.
- SVI người dùng/voice/máy chủ/quản trị là passive interface: quảng bá subnet nhưng không hình thành láng giềng OSPF với máy trạm.
- Router ID dùng loopback /32 duy nhất; reference bandwidth dự kiến 100 Gb/s thống nhất.
- Tunnel chính cost 10, tunnel phụ 100 ở cả hai đầu.
- HQ chỉ quảng bá default route có điều kiện khi còn Internet hợp lệ; chi nhánh ưu tiên default route cục bộ, dùng route cụ thể qua VPN cho mạng nội bộ. Không redistribute toàn bộ BGP.

### Liên kết L3 /30

| Liên kết | Subnet |
|---|---|
| Core1–Core2 | 10.100.0.0/30 |
| Core1–D-A1/A2/B1/B2 | 10.100.0.4/30; .8/30; .12/30; .16/30 |
| Core2–D-A1/A2/B1/B2 | 10.100.0.20/30; .24/30; .28/30; .32/30 |
| HQ Edge–Core1/Core2 | 10.100.0.36/30; .40/30 |
| Edge–Collapsed Core B1/B2/B3 | 10.100.1.0/30; .4/30; .8/30 |

Địa chỉ hai đầu là network +1/+2; cần quy định rõ đầu nào dùng địa chỉ nào khi dựng bảng cấu hình. Các địa chỉ viết tắt kế thừa tiền tố của cùng hàng.

Loopback 10.100.2.0/24 cấp /32: Core 1/2 `.1/.2`; D-A1/A2/B1/B2 `.3–.6`; HQ Edge `.7`; Edge/Collapsed Core B1 `.11/.12`, B2 `.21/.22`, B3 `.31/.32`.

## 6. BGP, Dual-ISP và NAT (mục 4.4)

OSPF tìm đường trong doanh nghiệp; eBGP trao đổi tuyến giữa WAN Edge HQ và ISP. NAT/PAT đổi địa chỉ nguồn private sang địa chỉ WAN phù hợp khi truy cập Internet.

| Kết nối | Subnet | IP doanh nghiệp | IP ISP |
|---|---|---|---|
| HQ–ISP1 | 192.0.2.0/30 | 192.0.2.2 | 192.0.2.1 |
| HQ–ISP2 | 198.51.100.0/30 | 198.51.100.2 | 198.51.100.1 |
| B1 | 203.0.113.0/30 | 203.0.113.2 | 203.0.113.1 |
| B2 | 203.0.113.4/30 | 203.0.113.6 | 203.0.113.5 |
| B3 | 203.0.113.8/30 | 203.0.113.10 | 203.0.113.9 |

- ASN mô phỏng: HQ 65000, ISP1 65001, ISP2 65002. IP WAN là dải tài liệu và ASN private, chỉ dùng trong lab.
- ISP giả lập phải định tuyến được giữa các WAN subnet để VPN peer tiếp cận nhau.
- HQ nhận default route 0.0.0.0/0, Local Preference 200 cho ISP1, 100 cho ISP2; lọc tuyến và không quảng bá mạng private ra Internet.
- NAT/PAT theo IP WAN; miễn NAT lưu lượng VPN đi tới mạng nội bộ.
- Khi ISP1 mất tuyến, chọn ISP2. Nếu cổng vẫn up nhưng Internet phía sau lỗi, cần giám sát reachability và gắn với chọn tuyến/tunnel; chưa có cấu hình cụ thể.
- Giữ đường underlay tới VPN peer đi đúng ISP, không để peer phụ thuộc vào chính tunnel. NAT/SSL VPN session cũ có thể ngắt và cần kết nối lại.

## 7. IPsec VPN – kết nối văn phòng (mục 4.5)

IPsec bảo vệ lưu lượng giữa các site qua Internet. Hub-and-Spoke là cấu trúc kết nối: HQ là Hub, các chi nhánh chỉ lập tunnel về HQ. B1 muốn sang B2 thì đi qua Hub nếu chính sách cho phép.

- Chọn route-based VTI: tunnel là giao diện logic có IP để OSPF hoạt động trên đó. IKEv2 thương lượng khóa; IPsec ESP tunnel mode bảo vệ dữ liệu.
- Mỗi chi nhánh có hai tunnel tới hai địa chỉ WAN của cùng HQ Edge. Tổng 6 tunnel, không phải 6 đường Internet vật lý riêng.

| Tunnel | Subnet | IP HQ / Branch | Cost OSPF |
|---|---|---|---:|
| B1 chính | 10.100.3.0/30 | .1 / .2 | 10 |
| B1 phụ | 10.100.3.4/30 | .5 / .6 | 100 |
| B2 chính | 10.100.3.8/30 | .9 / .10 | 10 |
| B2 phụ | 10.100.3.12/30 | .13 / .14 | 100 |
| B3 chính | 10.100.3.16/30 | .17 / .18 | 10 |
| B3 phụ | 10.100.3.20/30 | .21 / .22 | 100 |

IP viết tắt có tiền tố 10.100.3. Tunnel chính đến HQ 192.0.2.2; phụ đến 198.51.100.2. Hai tunnel cùng tồn tại, OSPF ưu tiên chính. Mỗi branch vẫn chỉ có một WAN link, không dự phòng được khi ISP tại branch mất.

Bảo mật đề xuất: AES-256-GCM, ECDH group 19, PFS nếu hỗ trợ; chứng thư hoặc PSK riêng từng peer trong lab; IKE liveness/DPD, rekey, MTU/MSS. Không ghi khóa thật vào báo cáo. Chưa xác nhận các tính năng này trên Packet Tracer.

Ví dụ B1 truy cập 10.10.16.10: PC → Access → Collapsed Core → Edge B1 → tunnel IPsec → HQ Edge giải mã → Core → Distribution A → VLAN 70 → server. Gói phản hồi được định tuyến ngược; ACL/firewall phải cho phép dịch vụ cần thiết.

## 8. SSL VPN, 2FA và chính sách truy cập (mục 4.6)

Site-to-site nối cả mạng văn phòng; client-to-site nối từng nhân viên làm việc từ xa.

1. Nhân viên mở VPN client, kết nối tên miền VPN HQ.
2. Client kiểm tra chứng thư TLS của server.
3. Gateway xác thực mật khẩu và OTP qua AAA/MFA tương thích.
4. Nếu hợp lệ, client được cấp IP từ 10.50.0.0/24 (dự kiến .10–.249) và các route được cấp quyền.
5. Người dùng chỉ truy cập tài nguyên theo nhóm quyền; gateway ghi log.

- 100 phiên đồng thời, dự kiến license từ 120 phiên nếu cần tăng trưởng.
- Split tunnel: chỉ các mạng nghiệp vụ được cấp quyền đi qua VPN; Internet thông thường đi trực tiếp.
- Điểm truy cập dự phòng dùng WAN ISP2 với tên miền/chứng thư phù hợp; người dùng có thể phải kết nối lại.
- AAA (Authentication, Authorization, Accounting) xác thực, phân quyền, ghi nhận; MFA bổ sung yếu tố xác thực. OTP là mã dùng một lần.
- ACL tại SVI hạn chế lưu lượng liên VLAN; firewall tại WAN/VPN lọc theo phiên. VLAN tự nó không phải cơ chế phân quyền đầy đủ.

| Nguồn | Đích | Chính sách dự kiến |
|---|---|---|
| VLAN người dùng | Máy chủ nghiệp vụ, DNS | Cho phép dịch vụ cần thiết |
| Người dùng/VPN thông thường | Quản trị, phòng ban khác | Từ chối mặc định; ngoại lệ được duyệt |
| Voice VLAN | IP-PBX, DHCP, DNS, NTP, media | Cho phép theo nhu cầu thoại |
| Máy quản trị được cấp quyền | Thiết bị mạng/máy chủ | SSH, HTTPS, SNMPv3 nếu cần |
| Internet | HQ Edge/VPN | Chỉ TLS VPN, IKE/ESP/NAT-T cần thiết |

Phải xác minh luồng phản hồi, provisioning và media thoại khi viết ACL thực tế; không mở quyền quản trị cho toàn bộ IT/VPN.

## 9. Dịch vụ mạng, điện thoại IP và QoS (mục 4.7)

| Dịch vụ | IP tại HQ (VLAN 70) |
|---|---|
| Ứng dụng/lưu trữ | 10.10.16.10 |
| DHCP/DNS | 10.10.16.11 |
| IP-PBX/provisioning | 10.10.16.12 |
| AAA/MFA | 10.10.16.13 |
| NTP/Syslog | 10.10.16.14 |

- DHCP tự cấp IP/mask/gateway/DNS; DHCP relay chuyển yêu cầu từ VLAN khác về DHCP HQ. Chi nhánh cấp DHCP cục bộ để vẫn nhận IP khi WAN mất; dịch vụ HQ có thể không truy cập được.
- DNS phân giải tên; NTP đồng bộ giờ; Syslog thu nhật ký.
- IP Phone dùng PoE và Voice VLAN; PC nối qua điện thoại, frame dữ liệu không gắn thẻ tại cổng này, voice gắn thẻ VLAN. Điện thoại nhận IP, provisioning (ví dụ option 150 nếu dùng Cisco TFTP), đăng ký SIP với IP-PBX.
- IP-PBX điều khiển cuộc gọi; SIP là báo hiệu, RTP mang âm thanh. Không giả định mọi luồng RTP luôn đi qua IP-PBX.
- Số máy lẻ: HQ 1000–2399; B1 3000–3199; B2 4000–4199; B3 5000–5199.
- QoS ưu tiên thoại có giới hạn khi đường truyền nghẽn; DSCP EF cho RTP, SIP lớp riêng. QoS nội bộ không bảo đảm độ trễ Internet công cộng.
- Giả định 40 cuộc gọi đồng thời ra ngoài mỗi chi nhánh (20% × 200); 100 kb/s mỗi hướng mỗi luồng G.711 gồm overhead thường → 4 Mb/s mỗi hướng trước IPsec. Dự kiến 5 Mb/s/chi nhánh và 15 Mb/s tại Hub cho ba chi nhánh; cần đo theo codec, overhead và lưu lượng thật.
- WAN dự kiến 100 Mb/s mỗi chi nhánh; 1 Gb/s mỗi ISP HQ. Chưa có đo thông lượng hay lựa chọn thiết bị chính thức.

## 10. Một luồng dữ liệu để hiểu cả hệ thống

Ví dụ PC Branch 1 mở phần mềm ở HQ:

1. DHCP cục bộ cấp IP, mask, gateway.
2. PC thấy 10.10.16.10 ngoài subnet nên gửi frame tới gateway Collapsed Core.
3. Collapsed Core dùng route OSPF để chuyển tới Edge B1.
4. Edge chọn tunnel chính theo route, IPsec mã hóa gói tin, gửi qua Internet giả lập (không NAT lưu lượng nội bộ theo chính sách).
5. HQ Edge giải mã, dùng route nội bộ chuyển qua Core/Distribution A tới server VLAN 70.
6. ACL/firewall kiểm soát quyền truy cập; server phản hồi theo đường định tuyến ngược.

Nếu đường tunnel chính mất, OSPF dự kiến chọn tuyến thay thế qua tunnel phụ; phải kiểm thử thực tế. Nếu Edge HQ hỏng thì cả hai tunnel có thể mất.

## 11. Bàn giao sang Mốc 3 – trình tự đề xuất

Đây là trình tự triển khai bổ sung cho việc học, không phải kết quả thực nghiệm và không thay đổi báo cáo.

- [ ] Kiểm tra phiên bản Packet Tracer, danh sách thiết bị và khả năng hỗ trợ L3/HSRP/OSPF/BGP/VoIP/VTI/IKEv2/SSL VPN/OTP. Không giả định hỗ trợ đầy đủ.
- [ ] Dựng topology đại diện HQ, giữ 2 Core + 4 Distribution; dùng ít Access Switch và endpoint hơn thực tế, nhưng giữ đủ VLAN và đường dự phòng cần kiểm thử.
- [ ] Tạo VLAN, trunk, SVI, gateway và IP tĩnh cho thiết bị/server; thử kết nối cùng VLAN và liên VLAN.
- [ ] Tạo HSRP, STP, liên kết L3 và OSPF; ngắt một uplink/Distribution Active và kiểm tra chuyển đổi.
- [ ] Dựng một branch mẫu rồi nhân bản hai branch còn lại với IP riêng.
- [ ] Dựng WAN/ISP giả lập, BGP, default route và NAT; xác minh reachability giữa các WAN peer.
- [ ] Triển khai IPsec/OSPF qua tunnel theo khả năng công cụ; không thay thế âm thầm bằng đường không mã hóa nếu đề yêu cầu VPN.
- [ ] Triển khai SSL VPN/MFA, dịch vụ thoại, DHCP/DNS, ACL và QoS theo tính năng có thật. Nếu không hỗ trợ, xin giảng viên duyệt công cụ/phạm vi thay thế.
- [ ] Lưu cấu hình, ảnh topology, log và kết quả kiểm thử thật; cập nhật báo cáo nếu phương án triển khai thay đổi.

## 12. Tiêu chí kiểm thử dự kiến (mục 5.1)

| Hạng mục | Bằng chứng cần thu thập |
|---|---|
| VLAN/DHCP | IP, gateway, VLAN đúng; không trùng IP |
| HSRP/STP/OSPF | Gateway tiếp quản; tuyến dự phòng; thời gian mất kết nối |
| BGP/Dual-ISP | Ngắt ISP1, default route chuyển sang ISP2, Internet kết nối lại |
| IPsec | Tunnel/SA, route và truy cập liên site; ngắt chính thử phụ |
| SSL VPN/2FA | OTP đúng/sai, IP pool, quyền truy cập, kết nối lại ISP2 |
| VoIP/bảo mật | Gọi nội bộ/liên site, ACL cho phép/từ chối, QoS khi có tải |

## 13. Tự kiểm tra nhanh

1. HSRP và STP có giải quyết cùng một vấn đề không? Không: HSRP dự phòng gateway, STP chống vòng lặp L2.
2. OSPF và BGP khác gì? OSPF định tuyến nội bộ; eBGP trao đổi tuyến với ISP tại HQ trong thiết kế này.
3. Vì sao có sáu tunnel? Mỗi chi nhánh nối về hai IP WAN của HQ.
4. Site-to-site và client-to-site khác gì? Nối mạng với mạng, so với nối từng thiết bị người dùng vào mạng.
5. Tại sao VPN không cần NAT lưu lượng nội bộ? Các subnet site không trùng nhau và được định tuyến qua tunnel; NAT cần áp dụng đúng chính sách cho Internet.
6. Mạng có phải không điểm lỗi đơn? Không, còn WAN Edge HQ, các thiết bị đơn lẻ và một đường WAN tại mỗi branch.
7. Tại sao có 51 Access Switch nhưng không dựng 51 trong mô phỏng? Số lượng thiết kế theo năng lực cổng thực tế, mô hình đại diện nhằm chứng minh tính năng; phải giữ các thành phần cần kiểm thử.

**Kết luận:** Mốc 2 là thiết kế, không phải triển khai. Chưa có model thiết bị được chốt, kết quả kiểm thử hoặc xác nhận đầy đủ khả năng mô phỏng. Mốc 3 mới bắt đầu dựng và cấu hình.


---

## 14. Mốc 3 – lộ trình và trạng thái hiện hành

| Checkpoint | Phạm vi | Trạng thái |
|---|---|---|
| 3A | Dựng topology LAN HQ, kiểm tra model/cổng/tính năng | Đủ 15 thiết bị, 22 dây theo ảnh, 15/15 liên kết switch–switch xác nhận CDP; còn xác minh endpoint, version PT và lưu bản mới |
| 3B | VLAN/trunk/SVI, HSRP, STP, routed links, OSPF tại HQ | Sẵn sàng bàn giao Codex để sinh cấu hình; chưa sinh/áp dụng/kiểm thử |
| 3C | Branch 1 mẫu, sau đó Branch 2 và 3 | Chưa làm |
| 3D | WAN/ISP giả lập, BGP, NAT, kiểm tra underlay | Chưa làm |
| 3E | IPsec và remote VPN/MFA theo công cụ đã xác minh | Chưa làm |
| 3F | DHCP/DNS, IP Phone/IP-PBX, ACL, QoS | Chưa làm |

Mốc 4 dành cho kiểm thử tích hợp, Mốc 5 hoàn thiện báo cáo. Kiểm thử khói tại từng checkpoint không thay thế Mốc 4. Không tạo đủ số endpoint thực tế. Không dùng hình hoặc cấu hình dự kiến như bằng chứng đã chạy.

## 15. Mốc 3A – mô hình HQ đại diện

Ứng viên model Packet Tracer: 6 × 3560-24PS (2 Core + 4 Distribution), 2 × 2960-24TT (Access), 6 × PC-PT, 1 × Server-PT. Tổng 15 thiết bị. Đã xác nhận model qua ảnh và CLI HQ-C1; chưa biết phiên bản ứng dụng Packet Tracer và chưa thử các giao thức nâng cao. Model lab không đại diện năng lực 10/25 Gb/s, PoE+ 48 cổng hoặc số lượng cổng triển khai thực tế.

| Loại | Tên hiển thị và hostname dự kiến |
|---|---|
| Core | HQ-C1, HQ-C2 |
| Distribution A | HQ-DA1, HQ-DA2 |
| Distribution B | HQ-DB1, HQ-DB2 |
| Access | HQ-AA1, HQ-AB1 |
| Endpoint A | PC-A-KD1, PC-A-KD2, PC-A-TC, SRV-HQ |
| Endpoint B | PC-B-VH, PC-B-IT, PC-B-NS |

Sơ đồ logic (không phải ảnh topology thực nghiệm):

```mermaid
flowchart TD
 C1[HQ-C1] --- C2[HQ-C2]
 C1 --- DA1[HQ-DA1]
 C1 --- DA2[HQ-DA2]
 C1 --- DB1[HQ-DB1]
 C1 --- DB2[HQ-DB2]
 C2 --- DA1
 C2 --- DA2
 C2 --- DB1
 C2 --- DB2
 DA1 --- DA2
 DB1 --- DB2
 DA1 --- AA[HQ-AA1]
 DA2 --- AA
 DB1 --- AB[HQ-AB1]
 DB2 --- AB
 AA --- A1[PC-A-KD1]
 AA --- A2[PC-A-KD2]
 AA --- A3[PC-A-TC]
 AA --- S[SRV-HQ]
 AB --- B1[PC-B-VH]
 AB --- B2[PC-B-IT]
 AB --- B3[PC-B-NS]
```

## 16. Port map HQ – switch–switch đã chốt theo CDP; endpoint chờ xác minh

`Fa` = FastEthernet; `Gi` = GigabitEthernet. Dùng Auto-Choose Connection Type khi nối. Toàn bộ bảng 16.1–16.2 dựa trên CDP mới nhất (15/15). Bảng endpoint 16.3 không được suy đoán theo thứ tự kéo dây. Mọi mapping cũ dùng Fa0/1–2 cho endpoint bị hủy vì hai cổng này là trunk uplink thực tế trên cả hai Access Switch. Dùng FastEthernet ở một số liên kết L3 để đủ cổng; đây chỉ là lab chức năng, không phải mô phỏng băng thông triển khai thật.

### 16.1. Liên kết L3 (địa chỉ từ Mốc 2, đầu trái +1, đầu phải +2)

| Đầu trái | Cổng | Đầu phải | Cổng | Subnet | IP trái | IP phải |
|---|---|---|---|---|---|---|
| HQ-C1 | Fa0/2 | HQ-C2 | Fa0/1 | 10.100.0.0/30 | 10.100.0.1 | 10.100.0.2 |
| HQ-C1 | Fa0/1 | HQ-DA1 | Fa0/1 | 10.100.0.4/30 | 10.100.0.5 | 10.100.0.6 |
| HQ-C1 | Fa0/3 | HQ-DA2 | Fa0/1 | 10.100.0.8/30 | 10.100.0.9 | 10.100.0.10 |
| HQ-C1 | Fa0/4 | HQ-DB1 | Fa0/1 | 10.100.0.12/30 | 10.100.0.13 | 10.100.0.14 |
| HQ-C1 | Fa0/5 | HQ-DB2 | Fa0/1 | 10.100.0.16/30 | 10.100.0.17 | 10.100.0.18 |
| HQ-C2 | Fa0/2 | HQ-DA1 | Fa0/2 | 10.100.0.20/30 | 10.100.0.21 | 10.100.0.22 |
| HQ-C2 | Fa0/3 | HQ-DA2 | Fa0/2 | 10.100.0.24/30 | 10.100.0.25 | 10.100.0.26 |
| HQ-C2 | Fa0/4 | HQ-DB1 | Fa0/2 | 10.100.0.28/30 | 10.100.0.29 | 10.100.0.30 |
| HQ-C2 | Fa0/5 | HQ-DB2 | Fa0/2 | 10.100.0.32/30 | 10.100.0.33 | 10.100.0.34 |

Dự kiến dành Gi0/2 của mỗi Core cho WAN Edge sau này (kiểm tra cổng còn trống); dùng subnet HQ Edge–Core từ Mốc 2. Chưa nối WAN Edge. Các cổng ở bảng L3 phải được cấu hình routed port (`no switchport`) ở 3B, không trunk; trước cấu hình có thể xuất hiện STP blocking.

### 16.2. Liên kết L2 trunk (3B mới cấu hình)

| Thiết bị 1 | Cổng | Thiết bị 2 | Cổng | VLAN cho phép |
|---|---|---|---|---|
| HQ-DA1 | Fa0/4 | HQ-DA2 | Fa0/4 | 10,20,60,70,80 |
| HQ-DB1 | Fa0/4 | HQ-DB2 | Fa0/4 | 30,40,50,61,81 |
| HQ-DA1 | Fa0/3 | HQ-AA1 | Fa0/1 | 10,20,60,70,80 |
| HQ-DA2 | Fa0/3 | HQ-AA1 | Fa0/2 | 10,20,60,70,80 |
| HQ-DB1 | Fa0/3 | HQ-AB1 | Fa0/1 | 30,40,50,61,81 |
| HQ-DB2 | Fa0/3 | HQ-AB1 | Fa0/2 | 30,40,50,61,81 |

Không gộp uplink đến hai Distribution độc lập thành EtherChannel. Trunk ngang dùng một đường vật lý trong lab cơ sở.

### 16.3. Endpoint (cổng Access xác nhận bằng ảnh nhãn cổng; IP tĩnh thử nghiệm chỉ đặt sau khi tạo VLAN)

| Thiết bị | Cổng Access Switch | VLAN | IP/prefix | Gateway |
|---|---|---:|---|---|
| PC-A-KD1 | HQ-AA1 Fa0/3 | 10 | 10.10.0.10/23 | 10.10.0.1 |
| PC-A-KD2 | HQ-AA1 Fa0/4 | 10 | 10.10.0.11/23 | 10.10.0.1 |
| PC-A-TC | HQ-AA1 Fa0/5 | 20 | 10.10.2.10/23 | 10.10.2.1 |
| SRV-HQ | HQ-AA1 Fa0/6 | 70 | 10.10.16.10/24 | 10.10.16.1 |
| PC-B-VH | HQ-AB1 Fa0/3 | 30 | 10.10.4.10/23 | 10.10.4.1 |
| PC-B-IT | HQ-AB1 Fa0/4 | 40 | 10.10.6.10/24 | 10.10.6.1 |
| PC-B-NS | HQ-AB1 Fa0/5 | 50 | 10.10.7.10/24 | 10.10.7.1 |

**Đã xác nhận endpoint:** ảnh `image(20261202-082605).webp` hiển thị nhãn 7 cổng Access và Fa0 ở phía PC/Server; Fa0/1–2 trên mỗi Access vẫn là trunk theo CDP. Xem mục 23. /23 = 255.255.254.0; /24 = 255.255.255.0; /30 = 255.255.255.252. Các IP máy trạm là tạm thời, tránh trùng khi bật DHCP sau này. Voice và management VLAN vẫn tạo trong 3B; endpoint thoại và máy quản trị riêng bổ sung khi cần kiểm thử. Không suy ra các VLAN chưa có endpoint đã được kiểm thử. 15 liên kết switch-switch + 7 endpoint = 22 dây.

## 17. Thao tác 3A và kiểm tra hỗ trợ

1. Mở PT, ghi lại phiên bản tại Help > About (nếu giao diện khác, xem mục About tương ứng).
2. Tạo workspace mới, đặt 15 thiết bị đúng tên hiển thị; đặt hostname Cisco IOS sau hoặc cùng bước cấu hình. Tên hiển thị không tự đổi hostname CLI.
3. Cắm dây theo bảng. Các liên kết switch-switch có thể dùng Auto; thiết bị đầu cuối dùng straight-through hoặc Auto.
4. Trên một 3560 thử `enable`, `show version`, `show ip interface brief`, `configure terminal`, `ip routing`, `interface fastEthernet 0/1`, `no switchport`, `end`. Nếu không lỗi, đây mới là kiểm tra khả năng cơ bản; cổng thử chính là cổng L3 dự kiến. Nếu lệnh không hỗ trợ, ghi lại lỗi, không cố thay đổi model toàn bộ khi chưa xác định nguyên nhân. Chưa gán IP tại 3A.
5. Lưu `NT113_Moc03A_HQ_Topology.pkt`. Chụp ảnh topology và output CLI; không cần mọi đèn xanh trước khi cấu hình vì STP có thể block trong trạng thái L2 mặc định.
6. Exit criteria: đúng 8 switch + 7 endpoint, đúng 22 cáp/cổng, lưu .pkt mở lại được, ghi nhận version/model và lệnh thử. Chưa có tiêu chí ping đạt ở 3A.

Tham khảo kiểm tra khả năng mô phỏng: Cisco PT FAQ https://tutorials.ptnetacad.net/help/default/faqTroubleShoot.htm ; tài liệu Cisco về HSRP trên Catalyst 3560 https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst3560/software/release/15-0_2_se/configuration/guide/scg3560/swhsrp.html . Tài liệu IOS thật không chứng minh lệnh có trong simulator; hỗ trợ cụ thể phải kiểm tra tại máy.

## 18. Bàn giao cho Jarvis máy / Codex

Không tự tuyên bố có thể thao tác PT GUI, không tự sửa nhị phân .pkt. Người dùng thao tác và trả output. Có thể sinh cấu hình dạng text cho 3B ngay dựa vào port map switch–switch đã xác nhận; phần endpoint để riêng, cần xác nhận mapping trước khi sinh đoạn lệnh cố định hoặc áp dụng; không cấu hình toàn bộ WAN/VPN ngay. Nếu chưa có workspace, người dùng chọn thư mục trước. Cấu trúc đề xuất (chưa tạo trên máy):

```
NT113/
  context/NT113_Moc_03B_Context.md
  topology/NT113_Moc03A_HQ_Topology.pkt
  configs/hq/HQ-C1.txt ... HQ-AB1.txt
  configs/branches/
  configs/wan/
  scripts/validate_network.py
  evidence/
```

Prompt gợi ý (mục 22 là chỉ dẫn mới nhất): Đọc context mới nhất. Chỉ chuẩn bị checkpoint 3B; không cần chờ endpoint map để sinh core/distribution và trunk. Kiểm tra IP/subnet và port map bằng Python ipaddress, phát hiện trùng cổng hoặc IP. Sinh 8 file cấu hình riêng, chia theo thứ tự VLAN/trunk/SVI/HSRP/STP rồi routed port/OSPF. Tách các lệnh chưa xác nhận hỗ trợ, không giả định PT chạy đủ IOS. Cung cấp hướng dẫn paste theo từng thiết bị và lệnh show. Không chỉnh file .pkt, không bịa log hoặc kết quả. Không mở rộng phạm vi, commit/push chỉ khi tôi yêu cầu. Báo lỗi, giả định, khác biệt với thiết kế.

3B cần thực hiện tuần tự: chuyển đủ hai đầu của các liên kết L3 sang routed port trước để cô lập vòng lặp L2 (có thể tạm shutdown từng link khi chuyển); tạo VLAN và trunk, STP root theo bảng Mốc 2, SVI và HSRP; cấu hình endpoint sau khi xác minh cổng, loopback và OSPF area 0; ping cùng VLAN, liên VLAN cùng khu, liên khu, server; kiểm tra HSRP/STP/OSPF và failover cơ bản. Chưa áp ACL chặn liên phòng ban cho đến khi baseline routing chạy; 3F kiểm tra lại với chính sách thực tế. Lệnh kiểm tra dự kiến: `show vlan brief`, `show interfaces trunk`, `show ip interface brief`, `show standby brief`, `show spanning-tree`, `show ip ospf neighbor`, `show ip route`, `ping`. Tính năng tracking nâng cao kiểm tra riêng.

## 19. Bàn giao Claude / slide

Dùng thông tin Mốc 0–2 làm nội dung thiết kế; 3A đã có ảnh topology HQ đủ dây và CDP xác nhận toàn bộ liên kết switch–switch; endpoint đã xác minh bằng ảnh; xem mục 23. Phân biệt rõ quy mô 2.000 người/51 Access Switch thật theo thiết kế và mô hình 15 thiết bị HQ ban đầu. Không ghi 15 thiết bị là toàn mạng cuối cùng. Không sử dụng screenshot giả, không báo tỷ lệ thành công hay thời gian hội tụ khi chưa có evidence. Báo cáo Word do người dùng tự chỉnh là tài liệu thiết kế chuẩn. Slide phải cập nhật lại sau 3B–3F và Mốc 4.

## 20. Changelog và vấn đề chưa giải quyết

- Kế thừa nguyên văn nội dung Mốc 2, thêm phạm vi đề gốc, checkpoint 3A–3F, port map HQ và IP tĩnh thử nghiệm, quy ước đầu trái/phải của subnet /30, bàn giao Codex/Claude.
- Không đổi địa chỉ VLAN, WAN, tunnel, HSRP role hay số lượng thiết bị triển khai thật. 3560/2960 là ứng viên mô phỏng, một số uplink FastEthernet chỉ dùng trong lab chức năng. Chưa xác nhận PoE, VTI/IKEv2, TLS VPN/OTP, BGP policy, IP-PBX/SIP/QoS hoặc các lệnh nâng cao trên thiết bị cụ thể.
- Tại thời điểm lập bản 01/12 chưa có bằng chứng triển khai; bản 02/12 đã có ảnh đủ dây và CDP ba switch, xem mục 21. Chưa có file .pkt để kiểm tra độc lập, chưa biết phiên bản ứng dụng Packet Tracer.
- File tiếp theo phải tích lũy toàn bộ context này, cập nhật phần hiện hành và changelog khi port map/model/thiết kế thay đổi; tránh giữ hai thông số mâu thuẫn mà không giải thích.


## 21. Lịch sử checkpoint 3A – 02/12/2026 02:40 ICT (đã được cập nhật bởi mục 22)

### Tiến độ và bằng chứng
- 00:17 ICT: người dùng xác nhận lưu .pkt, nối dây, sửa tên hiển thị; CLI HQ-C1 xác nhận WS-C3560-24PS, IOS mô phỏng 12.2(37)SE1, C3560-ADVIPSERVICESK9-M, 24 FastEthernet + 2 GigabitEthernet. `ip routing` và `no switchport` trên Fa0/1 được chấp nhận. Trước thử lệnh, Fa0/1–5 up/up, Gi0/1–2 down/down.
- 02:40 ICT: ảnh topology `image(3).webp` thể hiện đủ 15 thiết bị và 22 đường dây, gồm hai liên kết ngang Distribution mới. Người dùng xác nhận đổi tên. Ba ảnh CDP (`image(6).webp`, `image(20261201-193917).png`, `image(7).webp`) cung cấp output HQ-C1, HQ-DA2, HQ-DB2. Có các entry `Switch` cũ cùng cổng với hostname mới, phù hợp với CDP cache chưa hết hạn. Chỉ dùng các entry hostname mới để đối chiếu.
- 11/15 liên kết switch–switch được xác nhận ít nhất từ một đầu bằng CDP, cập nhật tại mục 16.1–16.2. Các liên kết đã xác minh đều dùng Fa; không dùng bản port map Gi/Fa cũ. HQ-C1 Fa0/1 đã thử `no switchport` và đúng là nối HQ-DA1 Fa0/1, một liên kết L3 dự kiến.
- Chưa xác nhận 4 liên kết switch–switch: C2–DA1, C2–DB1, DA1–AA1, DB1–AB1. Không suy diễn số cổng theo thứ tự kéo dây.
- 7 liên kết endpoint nhìn thấy trên ảnh, nhưng không đọc được số cổng Access. Bảng 16.3 vẫn là đề xuất. Chưa nhận .pkt để xác minh độc lập, chưa có bằng chứng lưu bản mới sau hai dây ngang và hostname. Phiên bản ứng dụng Packet Tracer chưa biết; IOS không phải version ứng dụng.
- Chưa có kết quả ping, trunk, OSPF, HSRP, failover. Đèn cam phù hợp với trạng thái STP/khởi tạo khi mạng chưa cấu hình; chưa xác minh trạng thái STP bằng CLI.

### Việc còn lại để đóng 3A
1. Chạy `show cdp neighbors` trên HQ-C2, HQ-AA1, HQ-AB1. Ba output này đủ để xác nhận 4 liên kết switch–switch còn thiếu nếu CDP hiển thị đủ neighbor; nếu thiếu thì kiểm tra đầu kia. Không cần gửi lại 3 output đã nhận.
2. Xem nhãn cổng hoặc hover từng dây endpoint trên hai Access Switch; ghi cổng gắn từng PC/Server. CDP không liệt kê endpoint thường. Có thể bật Always Show Port Labels in Logical Workspace trong Preferences nếu phiên bản hỗ trợ.
3. Ghi phiên bản PT (Help > About), lưu lại checkpoint .pkt; nếu chưa làm thì lưu running-config trên tám switch bằng `copy running-config startup-config`. Đối chiếu đủ 22 dây và không trùng cổng. Chỉ sau khi xác minh mới đóng 3A.

### Bàn giao hiện hành
- Codex: chưa sinh cấu hình final theo cổng cố định; chờ đủ port map. Có thể chuẩn bị script kiểm tra subnet độc lập. Không sửa .pkt, không coi lệnh chưa thử là đã chạy.
- Claude: ảnh thật chứng minh đã dựng topology HQ, không phải bằng chứng hệ thống đã vận hành.
- Changelog: giữ nguyên quy hoạch IP, VLAN, HSRP role, WAN, yêu cầu đề và báo cáo Word. Thay port map dự kiến bằng thông tin CDP đã xác nhận; đánh dấu `?` đối với các cổng chưa biết. Không đổi thiết kế L2/L3. Kế hoạch 3B–3F giữ nguyên.


## 22. Lịch sử checkpoint — Bàn giao Mốc 3B (được cập nhật bởi mục 23) (02/12/2026)

### Bằng chứng mới
- `image(8).webp`: HQ-C2 Fa0/1 ↔ HQ-C1 Fa0/2; Fa0/2 ↔ HQ-DA1 Fa0/2; Fa0/3 ↔ HQ-DA2 Fa0/2; Fa0/4 ↔ HQ-DB1 Fa0/2; Fa0/5 ↔ HQ-DB2 Fa0/2.
- `image(9).webp`: HQ-AA1 Fa0/1 ↔ HQ-DA1 Fa0/3; Fa0/2 ↔ HQ-DA2 Fa0/3.
- `image(10).webp`: HQ-AB1 Fa0/1 ↔ HQ-DB1 Fa0/3; Fa0/2 ↔ HQ-DB2 Fa0/3.
- 15/15 liên kết switch–switch xác nhận qua CDP, không trùng cổng. 9 routed links + 6 trunks. Các ảnh cùng các kết quả trước đó xác nhận hostname đủ tám switch. Không cần nối lại dây. 7 cổng endpoint chưa biết chính xác; ảnh boot log không chứng minh thiết bị nào nối vào cổng nào.
- Chưa nhận file .pkt, chưa xác nhận phiên bản ứng dụng PT, chưa xác nhận lưu bản mới sau đổi hostname/thêm dây. Người dùng cần Save As checkpoint 3A trước khi paste cấu hình. Không yêu cầu dừng việc sinh config vì những điểm này, nhưng chưa đóng checklist 3A hoàn toàn.

### Yêu cầu Codex (chỉ 3B, chuẩn bị offline)
1. Đọc toàn bộ file này. Bảng 16 và mục 22 là nguồn hiện hành. Không dùng bảng port map cũ. Không sửa báo cáo Word, .pkt hay các dự án khác; không commit/push nếu chưa được yêu cầu. Không giả định có quyền điều khiển GUI Packet Tracer.
2. Tạo `configs/hq/HQ-C1.txt`, `HQ-C2.txt`, `HQ-DA1.txt`, `HQ-DA2.txt`, `HQ-DB1.txt`, `HQ-DB2.txt`, `HQ-AA1.txt`, `HQ-AB1.txt` (các file lệnh IOS có thể paste theo từng giai đoạn), `scripts/validate_network.py`, `configs/hq/README.md` và một bảng IP endpoint kèm subnet mask/gateway. Có thể dùng thư mục mới trong workspace NT113 nếu chưa có cấu trúc. Không ghi đè file có sẵn mà chưa kiểm tra.
3. Chốt port map và kiểm tra bằng Python `ipaddress`: kiểm tra subnet không chồng lấn, các IP nằm trong subnet và là host hợp lệ, không trùng IP/cổng, đúng số link, đúng VLAN theo khu. Kiểm tra cả các cổng endpoint ứng viên không đụng trunk. Chỉ khẳng định kiểm tra offline đã chạy nếu có output thực tế.
4. Sinh cấu hình cơ sở cho 6 L3 switch và 2 Access Switch. Tách hướng dẫn thành các pha có thể dừng kiểm tra: routed port ở cả hai đầu của 9 liên kết L3, VLAN/trunk L2, Rapid PVST+/root, SVI/HSRP, loopback/OSPF, endpoint. Nếu file trên từng switch gồm nhiều pha, ghi rõ đoạn nào paste ở pha nào. Không paste toàn bộ mạng một lượt; không tạo vòng lặp L2 qua Core. Bảng 16.1 dùng /30 (255.255.255.252). Core không chứa VLAN người dùng.
5. Distribution tạo VLAN theo khu, SVI dùng host .2 cho D-A1/D-B1, .3 cho D-A2/D-B2; HSRP VIP host .1, group theo VLAN ID, priority 110/100, preempt cơ bản, STP root primary/secondary theo bảng mục 3–4. Kiểm tra support CLI, tách tracking nhiều uplink và preempt delay thành phần tùy chọn chưa xác nhận; không giảm priority chỉ do mất một uplink còn đường khác. Trunk 3560 có thể cần `switchport trunk encapsulation dot1q` trước mode trunk, 2960 không mặc định có lệnh đó. Rapid PVST+ nếu không hỗ trợ thì ghi lỗi và đề xuất PVST+ để kiểm thử cơ sở, không tự coi hai chế độ tương đương.
6. OSPF process 1/area 0, loopback ID theo mục 5, reference bandwidth 100000 Mbps nếu hỗ trợ thống nhất; passive-interface default rồi bỏ passive đúng các routed uplink nếu hỗ trợ; có thể dùng network statements/wildcards thay thế nếu cần. Không OSPF adjacency trên SVI người dùng, không phát default route giả khi chưa có WAN. Không cấu hình BGP, VPN, DHCP, ACL, VoIP, QoS lúc này. Voice/management VLAN có thể tạo sẵn nhưng chưa có endpoint kiểm thử. Có thể cấu hình management SVI của Access bằng IP tĩnh dự kiến 10.10.17.10/24 và 10.10.18.10/24 với gateway VIP tương ứng nếu validator xác nhận không xung đột; đây là quyết định mới đề xuất, không bắt buộc 3B.
7. Hai Access Switch: Fa0/1–2 là trunk; KHÔNG gán access VLAN/PortFast/BPDU Guard lên chúng. Sinh cấu hình trunk/STP/VLAN trước; tách phần endpoint thành template chưa thực thi, để người dùng xác nhận từng cổng (AA1 ứng viên Fa0/3–6, AB1 Fa0/3–5) rồi mới hoàn thiện. Không suy đoán thứ tự, không shutdown hàng loạt cổng chưa biết. Sau xác nhận, access mode và VLAN đúng, PortFast/BPDU Guard trên cổng đầu cuối nếu hỗ trợ. IP tĩnh theo bảng 16.3; chưa DHCP.
8. README: cách lưu bản .pkt trước khi chỉnh; lệnh paste không kèm dấu prompt, chế độ CLI cần thiết; show cdp neighbors, show ip interface brief, show vlan brief, show interfaces trunk, show spanning-tree, show standby brief, show ip ospf neighbor, show ip route; kiểm thử ping trực tiếp /30, gateway, cùng VLAN, liên VLAN và liên khu, SRV-HQ, failover HSRP/OSPF cơ bản, phục hồi link sau test. Trên LAN HQ dự kiến mỗi Core có 5 láng giềng OSPF, mỗi Distribution có 2 (nếu cả 9 link hoạt động và không có neighbor khác). Kiểm tra thực tế trước khi kết luận. Đừng bật ACL trước baseline. Lưu startup-config sau khi từng pha ổn định, Save As bản 3B. Nếu lỗi syntax thì dừng đoạn đó, cung cấp output và cách sửa tối thiểu; không tuyên bố mô phỏng đã chạy.
9. Báo cáo lại file đã tạo, kết quả validator, các giả định, lệnh còn cần thử, blocker, thứ tự thao tác tiếp theo. Dừng sau chuẩn bị 3B, chờ người dùng paste và gửi log thực tế.

### Changelog
- Bổ sung bốn liên kết CDP còn thiếu; bảng 16.1/16.2 thay thế port map ban đầu hoàn toàn. Loại bỏ mapping endpoint cũ vì xung đột uplink Fa0/1–2.
- Giữ nguyên kiến trúc, subnet/VLAN/IP endpoint, phân vai HSRP/STP, WAN/VPN và yêu cầu đề. OSPF process 1 và IP management Access nếu dùng là lựa chọn triển khai mới, chưa áp dụng.
- Tiến độ 3B: chỉ bàn giao chuẩn bị offline; chưa sinh file cấu hình IOS trong cuộc trò chuyện, chưa triển khai, chưa có ping/HSRP/OSPF/failover pass. Claude chỉ được trình bày topology đã dựng và thiết kế dự kiến, không ghi mạng đã vận hành.


## 23. Checkpoint 3B — Chốt endpoint, nhận bộ cấu hình offline (02/12/2026)

**Ưu tiên mục 23 khi nội dung lịch sử mâu thuẫn.** Bảng 16.1–16.3 là port map hiện hành.

- Ảnh `image(20261202-082605).webp`: nhãn cổng endpoint xác nhận AA1 Fa0/3 KD1, Fa0/4 KD2, Fa0/5 TC, Fa0/6 SRV; AB1 Fa0/3 VH, Fa0/4 IT, Fa0/5 NS. Mỗi đầu xa Fa0. Không đổi dây. 22/22 cáp đã xác định cổng. Có thể tắt nhãn cổng sau khi lưu ảnh.
- Thanh tiêu đề PT hiển thị `D:/NT113_Workspace/topology/NT113_Moc03B_HQ_LAN.pkt`. Đây là file đang mở, chưa đủ bằng chứng bản backup 3A và startup-config đã được lưu/mở lại. Phiên bản ứng dụng PT vẫn chưa xác nhận.
- Jarvis máy báo đã tạo tám file IOS và README, port_map, endpoint_ip, ENDPOINT_TEMPLATE, ADVANCED_OPTIONAL, ba script Python. Báo cáo validator PASS 1.024 phép kiểm tra, 0 lỗi; tám thử nghiệm chèn lỗi được phát hiện. Đây là kết quả do Codex báo, chưa chạy lại độc lập vì zip chỉ chứa configs/hq, không có scripts/evidence.
- Đã nhận `hq.zip` và đọc README, port_map, endpoint_ip, template, các khối P1 trên sáu L3 switch. Bảng cổng routed và IP /30 trong P1 phù hợp bảng 16.1. Không coi kiểm tra tĩnh là kết quả IOS. Các file Access chưa có P6 thực thi; template vẫn comment và dùng placeholder.
- Yêu cầu Codex cập nhật model/generator/validator, bảng endpoint, template hoặc tách P6 thực thi dựa trên 16.3; chạy lại validator. Không ghi đè các cấu hình P0–P5 đã sinh nếu không cần, không tự thay đổi .pkt/Word; dự án local không sử dụng Git.

### Thứ tự triển khai hiện hành theo README trong hq.zip

P0: giữ backup 3A, thu trạng thái cơ sở, kiểm tra hostname. P1A trên cả sáu L3: shutdown 18 đầu cổng của 9 link L3. P1B trên cả sáu: ip routing, no switchport, IP /30, giữ shutdown. Kiểm tra mode/IP hai đầu trước P1C. P1C trên cả sáu: no shutdown, kiểm tra 9 link up/up, ping trực tiếp 18 chiều. Thứ tự L3 C1, C2, DA1, DA2, DB1, DB2. Không paste cả file một lượt.

P2: tạo VLAN, trunk giữ shutdown trên 4 Distribution + 2 Access; P3A STP trên cả sáu; P3B bật trunk sau khi STP được xác minh. P4 SVI/HSRP trên 4 Distribution; P5 loopback/OSPF trên 6 L3; P5B kiểm tra reference bandwidth tùy chọn đồng nhất; P6 access port/IP endpoint theo mapping xác nhận. Không áp dụng ACL, WAN, BGP, VPN, DHCP, VoIP hoặc QoS lúc này.

**Trạng thái:** 3A hoàn tất mapping/topology; còn xác minh backup và version ứng dụng. 3B chỉ chuẩn bị offline, chưa có bằng chứng chạy P1–P6, ping, HSRP, STP, OSPF hay failover. Không ghi kết quả mô phỏng thành công trên slide/báo cáo cho đến khi có log.

**Changelog:** giữ IP, VLAN, topology và vai trò thiết bị; cập nhật 7 cổng endpoint thực tế, trạng thái bộ cấu hình, thứ tự pha từ README.

## 24. Checkpoint 3B — P1A/P1B/P1C (02/12/2026)

**Mục 24 ưu tiên hơn trạng thái lịch sử.** Giữ nguyên toàn bộ bảng IP/VLAN, port map 16.1–16.3 và kiến trúc.

### Chuẩn bị offline cập nhật
- Codex báo đã tạo HQ-AA1-P6.txt và HQ-AB1-P6.txt theo mapping 16.3, cập nhật model/generator/validator, README và bảng endpoint. P0–P5 không đổi theo đối chiếu hash do Codex báo. Validator PASS 1.067 phép kiểm tra, 0 lỗi, phát hiện đủ 15 trường hợp chèn lỗi. Chưa kiểm tra độc lập phiên bản script mới; hq.zip hiện có trong chat là phiên bản trước cập nhật P6. Không sửa .pkt, không Git theo báo cáo Codex.

### Bằng chứng thực tế P1
- Người dùng xác nhận P1A trên cả 6 L3 switch. Ảnh CLI ngày 02/12/2026 cho thấy P1B/P1C đã cấp đúng 18 IP và tất cả 18 đầu cổng up/up. 9 link L3 có phản hồi ping trực tiếp cả hai chiều. Các cổng trunk L2 chưa cấu hình theo P2/P3; không suy ra STP chỉ từ màu đèn.

| Thiết bị | IP theo thứ tự cổng Fa0/1 trở đi | Kết quả ping ban đầu |
|---|---|---|
| HQ-C1 | 10.100.0.5, .1, .9, .13, .17 | 5 đích, mỗi đích 4/5 |
| HQ-C2 | 10.100.0.2, .21, .25, .29, .33 | C1 5/5; 4 Distribution mỗi đích 4/5 |
| HQ-DA1 | 10.100.0.6, .22 | 2 đích 5/5 |
| HQ-DA2 | 10.100.0.10, .26 | 2 đích 5/5 |
| HQ-DB1 | 10.100.0.14, .30 | 2 đích 5/5 |
| HQ-DB2 | 10.100.0.18, .34 | 2 đích 5/5 |

- Ping ban đầu: 18/18 lượt có phản hồi, 81/90 ICMP echo thành công. Mẫu .!!!! trên 9 lượt đầu đến từng link phù hợp với ARP cold cache, chưa có packet capture chứng minh nguyên nhân tuyệt đối.
- Log HQ-C1 sau đó: show ip arp có đủ 5 neighbor (10.100.0.2, .6, .10, .14, .18), lần lượt MAC 0002.4A0E.4501, 00D0.9754.B301, 0004.9A4E.CC01, 0002.4A94.E701, 00D0.FF1C.2E01. Ping lại cả 5 đích đều 5/5, tổng 25/25. HQ-C2 chưa có log ping lại 4 Distribution; chiều ngược lại đã 100% trong lượt trước. Có thể tiếp tục P2 sau khi lưu checkpoint, nên bổ sung ping lại C2 để đủ bằng chứng warm-cache.
- Chưa thu lại toàn bộ running-config/mask/mode riêng của 18 port, chưa xác nhận version ứng dụng PT, startup-config hoặc backup đã được lưu ở checkpoint này. Hai thông báo Bad filename trên C1 trước ping chưa rõ nguyên nhân; không ngăn các ping được ghi nhận.

### Tiếp theo: P2–P3
- Lưu running-config của 6 L3 switch và Save As bản P1 riêng trước khi triển khai. P2, P3A, P3B dùng các file cấu hình hiện có, không cần Codex sinh lại. P2 trên DA1, DA2, DB1, DB2, AA1, AB1: tạo VLAN và cấu hình 6 trunk (12 đầu), giữ shutdown. Distribution Fa0/3–4; Access Fa0/1–2. VLAN khu A 10,20,60,70,80; khu B 30,40,50,61,81. Không chạy P2/P3 trên Core. Kiểm tra show vlan brief và running-config; trunk đang shutdown có thể không hiện trong show interfaces trunk.
- P3A trên cả 6 switch nêu trên: Rapid PVST+, root priority 24576, secondary 28672, Access 32768. Nếu mode bị từ chối, giữ trunk shutdown và thu lỗi, không tự đổi mode. P3B chỉ bật các trunk khi cả 6 đã hoàn thành P2/P3A. Kiểm tra show interfaces trunk, show spanning-tree; kiểm tra root từng VLAN theo bảng thiết kế, không yêu cầu mọi cổng forwarding. Khu A DA1 root 10/60/70, DA2 root 20/80; khu B DB1 root 30/61, DB2 root 40/50/81. Chưa chạy P4/P5/P6.
- Claude: có thể trình bày routed backbone HQ đã kiểm thử trực tiếp 9 link, nêu rõ kết quả ARP/ping như trên; không nói LAN end-to-end đã hoạt động. Codex: giữ nguyên P0–P5 theo bộ đã sinh nếu không có lỗi thực tế, cập nhật evidence, không tự sửa .pkt hoặc chuyển sang 3C.

**Changelog:** thêm kết quả Codex cập nhật P6, bằng chứng P1, ARP và kiểm thử ping; không đổi thiết kế. P2–P6, WAN/VPN/chi nhánh/dịch vụ vẫn chưa triển khai.


## 25. Checkpoint 3B — P2/P3A/P3B và bàn giao slide (02/12/2026, 19:32 ICT)

**Trạng thái mới nhất.** Kế thừa thiết kế, port map 16.1–16.3, các kết quả P1 ở mục 24 và bộ cấu hình Codex; không thay đổi thông số kỹ thuật. Người dùng đã đánh dấu hoàn thành P2, P3A, P3B trên cả sáu switch trong checklist (18/18 thao tác). Bằng chứng trực tiếp mới là output `show vlan brief`, `show interfaces trunk`, `show spanning-tree` của HQ-AA1 và HQ-AB1. Chưa thu đủ output của bốn Distribution riêng lẻ.

### 25.1. VLAN, trunk và Rapid PVST+ — kết quả trực tiếp

| Access | VLAN active theo thiết kế | Uplink trunk | Native VLAN | VLAN allowed trên cả hai uplink |
|---|---|---|---|---|
| HQ-AA1 | 10 KINH_DOANH_A; 20 TAI_CHINH_HC_A; 60 VOICE_A; 70 SERVER_A; 80 MANAGEMENT_A | Fa0/1, Fa0/2: on, 802.1q, trunking | 1 | 10,20,60,70,80 |
| HQ-AB1 | 30 VAN_HANH_B; 40 IT_B; 50 QUAN_LY_NS_B; 61 VOICE_B; 81 MANAGEMENT_B | Fa0/1, Fa0/2: on, 802.1q, trunking | 1 | 30,40,50,61,81 |

- 10/10 VLAN active đúng tên và khu vực; 4/4 uplink Access trunking. Allowed and active trên cả hai uplink đúng danh sách. Không suy ra toàn bộ 12 đầu trunk đã được xác minh riêng từ hai output này; liên kết ngang Distribution chưa có output trực tiếp riêng.
- `show spanning-tree` báo protocol rstp cho tất cả VLAN được liệt kê, phù hợp với Rapid PVST+ đã cấu hình. Access bridge priority cơ sở 32768; các root priority quan sát được là 24576 + VLAN ID. Cost trên uplink 19 theo log, phù hợp FastEthernet mô phỏng. Hai Access là root của VLAN 1 theo log, VLAN 1 không có trong danh sách allowed VLAN dữ liệu. Không coi đó là lỗi cần sửa trong checkpoint này.

| Access | VLAN | Root ID MAC quan sát | Root priority (gồm VLAN ID) | Root Port FWD | Alternate BLK | Root Distribution theo hướng kết nối và thiết kế |
|---|---:|---|---:|---|---|---|
| HQ-AA1 | 10 | 0002.1756.D23A | 24586 | Fa0/1 | Fa0/2 | HQ-DA1 |
| HQ-AA1 | 20 | 0010.115D.9797 | 24596 | Fa0/2 | Fa0/1 | HQ-DA2 |
| HQ-AA1 | 60 | 0002.1756.D23A | 24636 | Fa0/1 | Fa0/2 | HQ-DA1 |
| HQ-AA1 | 70 | 0002.1756.D23A | 24646 | Fa0/1 | Fa0/2 | HQ-DA1 |
| HQ-AA1 | 80 | 0010.115D.9797 | 24656 | Fa0/2 | Fa0/1 | HQ-DA2 |
| HQ-AB1 | 30 | 0001.C97B.E7A7 | 24606 | Fa0/1 | Fa0/2 | HQ-DB1 |
| HQ-AB1 | 40 | 0060.5CBC.3011 | 24616 | Fa0/2 | Fa0/1 | HQ-DB2 |
| HQ-AB1 | 50 | 0060.5CBC.3011 | 24626 | Fa0/2 | Fa0/1 | HQ-DB2 |
| HQ-AB1 | 61 | 0001.C97B.E7A7 | 24637 | Fa0/1 | Fa0/2 | HQ-DB1 |
| HQ-AB1 | 81 | 0060.5CBC.3011 | 24657 | Fa0/2 | Fa0/1 | HQ-DB2 |

Kết quả `Vlans in spanning tree forwarding state and not pruned`:
- HQ-AA1 Fa0/1: 10,60,70; Fa0/2: 20,80.
- HQ-AB1 Fa0/1: 30,61; Fa0/2: 40,50,81.

Kết luận: 10/10 VLAN có Root Port đúng hướng dự kiến và alternate port bị block. Root Distribution được suy ra từ port map CDP, cost và kết quả STP; chưa đối chiếu trực tiếp MAC/Bridge ID trên từng Distribution. Không nhầm phân bổ forwarding theo VLAN với EtherChannel hoặc cân bằng tải theo gói. Chưa thực hiện ngắt dây để kiểm thử hội tụ STP. Cổng endpoint vẫn thuộc VLAN 1 ở hai Access (`show vlan brief`), đúng trạng thái trước P6. Chưa ping endpoint, chưa cấu hình/kiểm thử thoại hoặc quản trị trên các VLAN tương ứng.

### 25.2. Trạng thái tiến độ tại thời điểm bàn giao

| Mốc/phase | Trạng thái | Bằng chứng hoặc giới hạn |
|---|---|---|
| 0–2 | Hoàn thành thiết kế | Báo cáo Word nháp 15 trang; không phải kết quả triển khai |
| 3A | Topology HQ, mapping hoàn tất | 15 thiết bị, 22 cáp; CDP + ảnh endpoint |
| 3B offline | Chuẩn bị xong | 8 file IOS + 2 file P6, 3 script Python; Codex báo 1.067 phép kiểm tra, 0 lỗi, 15 ca chèn lỗi được phát hiện; chưa chạy độc lập |
| P1A–C | Triển khai và kiểm tra kết nối trực tiếp | 18/18 cổng L3 up/up, 9/9 liên kết phản hồi hai chiều; C1 ping lại 25/25, C2 chưa có log ping lại 4 đích |
| P2/P3A/P3B | Đã triển khai; kiểm tra Access đạt | Log hai Access: 10/10 VLAN, 4/4 uplink trunk, 10/10 Root Port đúng hướng; kiểm tra chi tiết Distribution/failover bổ sung sau |
| P4 | Chưa triển khai | SVI, HSRP, gateway ảo |
| P5 | Chưa triển khai | Loopback, OSPF Area 0 |
| P6 | Đã chuẩn bị offline, chưa triển khai | Gán 7 cổng endpoint và IP tĩnh; chưa ping |
| 3C–3F | Chưa triển khai | Chi nhánh, WAN/BGP, VPN, dịch vụ và bảo mật |
| 4–5 | Chưa hoàn thành | Kiểm thử toàn hệ thống, báo cáo chính thức |

### 25.3. Công việc tiếp theo cho người dùng/Codex

- Lưu `copy running-config startup-config` trên sáu Distribution/Access vừa cấu hình (và kiểm tra đã lưu các Core). Save As bản checkpoint P3 riêng; giữ P1/3A. Chưa có bằng chứng thao tác lưu P3 đã thực hiện.
- Không cần sinh lại P0–P3 nếu không có lỗi. P4 dùng đúng block P4 trong bốn file Distribution; không paste nguyên file. Kiểm tra `show ip interface brief`, `show standby brief` trên cả bốn; kỳ vọng SVI up/up và Active/Standby theo bảng mục 3/4. Nếu HSRP/SVI lỗi hoặc chưa hội tụ, dừng và thu log. IP ảo .1, thiết bị thứ nhất .2, thứ hai .3. Tracking nhiều uplink/preempt delay vẫn tùy khả năng hỗ trợ, chưa cấu hình mặc định.
- Tiếp theo P5 trên sáu L3 switch: loopback/OSPF area 0; kỳ vọng 5 neighbor mỗi Core và 2 mỗi Distribution; kiểm tra bảng route. P6 sau khi các pha trước đạt: hai file HQ-AA1-P6.txt và HQ-AB1-P6.txt, IP tĩnh theo endpoint_ip.md; ping cùng VLAN, liên VLAN, liên khu, server, rồi kiểm thử failover và phục hồi. Chưa áp ACL/VoIP/WAN/VPN ở đây.
- Ghi nhận lỗi thực tế và kiểm thử có log. Không chỉnh .pkt/Word tự động, không Git, không tự mở rộng phạm vi.

### 25.4. Brief cho Claude — slide nháp có thể bắt đầu ngay

Mục tiêu: tạo slide thuyết trình môn Thiết kế mạng bằng tiếng Việt, dựa trên context này và báo cáo Word nháp nếu được cung cấp. Gợi ý 12–15 slide nội dung (không phải yêu cầu giảng viên), tối giản, sơ đồ và bảng ngắn thay cho đoạn văn; xây bố cục dễ chỉnh sửa. Đề tài 3 là tập đoàn thương mại, không tự đổi sang nhà máy/hospital/campus. Không tự đặt tên thành viên khác.

Khung nội dung: (1) tiêu đề; (2) bối cảnh 2.000 nhân viên và yêu cầu; (3) kiến trúc tổng thể HQ + 3 chi nhánh/100 remote; (4) HQ 3 lớp; (5) Branch collapsed core; (6) quy hoạch VLAN/IP; (7) thiết bị, dung lượng cổng, phân biệt quy mô thiết kế và mô phỏng; (8) HSRP/STP; (9) OSPF/BGP/Dual ISP; (10) Hub-and-Spoke IPsec và SSL VPN/2FA; (11) Voice VLAN/PoE/IP-PBX và ACL/dịch vụ; (12) mô hình HQ đã dựng; (13) kết quả P1 và P2–P3; (14) vị trí dành cho kiểm thử HSRP/OSPF/endpoint và failover; (15) kết luận/tiến độ. Có thể gộp hoặc tách slide cho mạch kể chuyện.

- Gắn nhãn **Đã triển khai/kiểm tra** chỉ cho bằng chứng tại mục 24–25. Thiết kế VPN, BGP, HSRP, OSPF, Voice, remote access và chi nhánh chưa có kết quả chạy; trình bày là phương án thiết kế, không phải tính năng đã hoạt động.
- Có thể dùng các con số 15 thiết bị, 22 cáp, 9/9 link L3 phản hồi, 18/18 cổng up/up, C1 ping lại 25/25, 10 VLAN active, 4 uplink trunking, 10/10 root port đúng hướng. Không nói toàn mạng ping 100%, không coi 1.067 phép kiểm tra Python là 1.067 bài kiểm thử Packet Tracer.
- Hình topology HQ thật lấy từ ảnh Packet Tracer do người dùng cung cấp (ví dụ image(20261202-111515).webp, ảnh sau P1); ảnh đó không chứng minh trạng thái P3. Chừa khung để thay ảnh HQ mới nhất sau P3/P6 và topology tổng thể khi có. Không tạo screenshot/CLI giả; sơ đồ logic tự vẽ phải ghi là minh họa thiết kế. Bảng/biểu đồ STP có thể dựng lại từ log mục 25.1 và ghi rõ là kết quả Access.
- Chừa slide hoặc placeholder có nhãn “Chưa kiểm thử — bổ sung sau” cho kết quả end-to-end, OSPF neighbor/route, HSRP failover, WAN/VPN, VoIP, bảo mật. Không bịa số hội tụ/băng thông; nêu giới hạn Packet Tracer về công nghệ nâng cao chưa xác minh.
- Thiết kế slide trước; để cập nhật ảnh và kết quả tại checkpoint sau mà không phải dựng lại deck. Không ép số slide hoặc chủ đề màu nếu người dùng có yêu cầu khác.

**Changelog:** cập nhật header và thêm mục 25 với log P2–P3, phân vai root port, tiến độ, bước P4–P6 và brief slide. Giữ nguyên toàn bộ phần thiết kế và lịch sử P1. Không thay đổi IP/VLAN/port map hoặc báo cáo Word.


## 26. Checkpoint 3B — P4/P5 (02/12/2026, 23:11 ICT)

**Trạng thái mới nhất, thay thế các trạng thái lịch sử ở mục 25.** Giữ nguyên IP/VLAN/port map và kiến trúc. Người dùng đã đánh dấu P4 trên 4 Distribution, P5 trên 6 L3 switch; log HSRP/OSPF và bảng route hai Core xác nhận hoạt động cơ bản. Chưa có log `show ip interface brief` của 20 SVI riêng, nhưng cả 20 bản ghi HSRP đều ở Active/Standby, các VLAN đã được quảng bá. Không khẳng định kiểm tra trực tiếp 20/20 SVI up/up khi chưa thu output đó.

### 26.1. HSRP — quan sát thực tế

| VLAN/group | Virtual IP | Active (IP SVI) | Standby (IP SVI) |
|---:|---|---|---|
| 10 | 10.10.0.1 | DA1 10.10.0.2 | DA2 10.10.0.3 |
| 20 | 10.10.2.1 | DA2 10.10.2.3 | DA1 10.10.2.2 |
| 60 | 10.10.8.1 | DA1 10.10.8.2 | DA2 10.10.8.3 |
| 70 | 10.10.16.1 | DA1 10.10.16.2 | DA2 10.10.16.3 |
| 80 | 10.10.17.1 | DA2 10.10.17.3 | DA1 10.10.17.2 |
| 30 | 10.10.4.1 | DB1 10.10.4.2 | DB2 10.10.4.3 |
| 40 | 10.10.6.1 | DB2 10.10.6.3 | DB1 10.10.6.2 |
| 50 | 10.10.7.1 | DB2 10.10.7.3 | DB1 10.10.7.2 |
| 61 | 10.10.12.1 | DB1 10.10.12.2 | DB2 10.10.12.3 |
| 81 | 10.10.18.1 | DB2 10.10.18.3 | DB1 10.10.18.2 |

Bốn ảnh `show standby brief`: 20 dòng, 10 cặp; mọi Active priority 110, Standby 100, cờ P (preempt) bật ở cả hai đầu. Vai trò trùng phân bổ STP root ở mục 25. Chưa thử chuyển đổi, chưa xác minh tracking hoặc preempt delay nâng cao.

### 26.2. OSPF — quan sát thực tế

| Switch | Router ID theo thiết kế và neighbor/loopback quan sát | Neighbor FULL |
|---|---|---:|
| HQ-C1 | 10.100.2.1 | 5 (C2, DA1, DA2, DB1, DB2) |
| HQ-C2 | 10.100.2.2 | 5 (C1, DA1, DA2, DB1, DB2) |
| HQ-DA1 | 10.100.2.3 | 2 (C1, C2) |
| HQ-DA2 | 10.100.2.4 | 2 (C1, C2) |
| HQ-DB1 | 10.100.2.5 | 2 (C1, C2) |
| HQ-DB2 | 10.100.2.6 | 2 (C1, C2) |

18 dòng neighbor FULL tương ứng 9 adjacency hai chiều. FULL/DR hoặc FULL/BDR là bình thường trên network type Ethernet mặc định; không đổi type để ép FULL/-. Log DB2 có thông báo LOADING to FULL. Không có neighbor trên SVI trong các bảng đã gửi. Chưa thu `show ip protocols`/`show ip ospf` để xác nhận chi tiết reference bandwidth, passive interface và area trực tiếp; Area 0 theo cấu hình đã chuẩn bị. Chưa áp dụng P5B nâng cao theo hướng dẫn trước; xác minh giá trị thực tế trước khi báo cáo, không tuyên bố 100 Gbps reference bandwidth đã cấu hình.

Mỗi Core báo 25 subnet, 5 mask: 10 subnet VLAN học qua OSPF, 9 subnet /30 (5 connected, 4 OSPF), 6 loopback /32 (1 connected, 5 OSPF). Tổng 19 prefix OSPF và 6 connected trên mỗi Core. 10 subnet VLAN đều có hai next hop cùng metric [110/2]:

| Nhóm VLAN | C1 next hops | C2 next hops |
|---|---|---|
| 10,20,60,70,80 | 10.100.0.6 (Fa0/1), 10.100.0.10 (Fa0/3) | 10.100.0.22 (Fa0/2), 10.100.0.26 (Fa0/3) |
| 30,40,50,61,81 | 10.100.0.14 (Fa0/4), 10.100.0.18 (Fa0/5) | 10.100.0.30 (Fa0/4), 10.100.0.34 (Fa0/5) |

110 là administrative distance của OSPF, 2 là metric quan sát. ECMP có trong routing table, chưa chứng minh phân phối traffic hoặc hội tụ khi lỗi. Không có default route (Gateway of last resort is not set), đúng phạm vi LAN chưa có WAN.

### 26.3. P6 — công việc tiếp theo (chưa chạy)

Lưu startup-config của 6 switch L3, kiểm tra backup P3; Save As một checkpoint P5 riêng, tiếp tục trên bản làm việc. Dùng hai file `configs/hq/HQ-AA1-P6.txt` và `HQ-AB1-P6.txt` do Codex báo đã sinh sau context v2; bản hq.zip được gửi trước cập nhật nên chưa kiểm tra trực tiếp hai file mới. Chỉ paste đúng switch ở dấu #; không sửa uplink Fa0/1–2. Bảng endpoint đã chốt:

| Endpoint | Switch/port | VLAN | IPv4 | Mask | Gateway |
|---|---|---:|---|---|---|
| PC-A-KD1 | AA1 Fa0/3 | 10 | 10.10.0.10 | 255.255.254.0 | 10.10.0.1 |
| PC-A-KD2 | AA1 Fa0/4 | 10 | 10.10.0.11 | 255.255.254.0 | 10.10.0.1 |
| PC-A-TC | AA1 Fa0/5 | 20 | 10.10.2.10 | 255.255.254.0 | 10.10.2.1 |
| SRV-HQ | AA1 Fa0/6 | 70 | 10.10.16.10 | 255.255.255.0 | 10.10.16.1 |
| PC-B-VH | AB1 Fa0/3 | 30 | 10.10.4.10 | 255.255.254.0 | 10.10.4.1 |
| PC-B-IT | AB1 Fa0/4 | 40 | 10.10.6.10 | 255.255.255.0 | 10.10.6.1 |
| PC-B-NS | AB1 Fa0/5 | 50 | 10.10.7.10 | 255.255.255.0 | 10.10.7.1 |

Kiểm tra `show vlan brief` và trunk còn hoạt động; nhập IP tĩnh tại Desktop > IP Configuration, DNS trống. Ping gateway từng endpoint, ping cùng VLAN KD1/KD2, liên VLAN cùng khu A/B, liên khu A/B, từng PC đến SRV-HQ và chiều ngược lại; lặp nếu ARP cold cache. Lưu log thật. Chưa có endpoint Voice/Management nên không tuyên bố kiểm thử lưu lượng các VLAN này. Chưa ACL/DHCP/VoIP/WAN/VPN.

Sau baseline đạt, kiểm thử failover theo README: A mất một uplink DA1 Fa0/1 (OSPF); B shutdown riêng SVI Vlan10 DA1 (HSRP); C shutdown uplink forwarding VLAN10 trên AA1 (STP); D hỏng cả DA1 tùy điều kiện. Phục hồi ngay từng lỗi trước bài tiếp theo, kiểm tra hội tụ/vai trò/ping; không lưu startup khi đang giả lập lỗi. Chưa track cả hai uplink, không kỳ vọng mất cả hai uplink nhưng HSRP còn Active sẽ tự xử lý. Chưa đo thời gian hội tụ. Sau P6 baseline và failover đạt, lưu cả 8 switch và bản .pkt, rồi mới chốt 3B và sang 3C. Chưa có xác nhận backup P3/P5 hoặc startup-config đã lưu.

### 26.4. Bàn giao Claude/Codex

- Claude: cập nhật slide kết quả P4/P5 từ dữ liệu mục 26 (10/10 nhóm HSRP, 9/9 adjacency FULL, 10/10 subnet VLAN trên mỗi Core, 25 prefix mỗi Core, ECMP hai next hop); có thể dùng ảnh CLI thật người dùng cung cấp. Không ghi end-to-end, failover, chi nhánh, WAN/VPN, thoại hay dịch vụ đã chạy. Giữ brief bố cục mục 25.4, thay các trạng thái HSRP/OSPF lịch sử bằng kết quả mới.
- Codex: không cần sinh lại cấu hình P0–P5 nếu chưa phát hiện lỗi, giữ P6 theo mapping đã xác nhận. Không tự sửa .pkt/Word, không Git. Các script và log validator phiên bản 1.067 assertion là kết quả do Codex báo, chưa kiểm chứng độc lập.

**Changelog:** cập nhật header, bổ sung mục 26 với bằng chứng HSRP/OSPF/ECMP thực tế và công việc P6. Không thay đổi kiến trúc, VLAN/IP, port map hoặc nội dung thiết kế trước đó. P4/P5 đạt kiểm tra cơ bản, P6/failover chưa thực hiện; 3B chưa hoàn thành.


## 27. Checkpoint 3B — P6 LAN HQ baseline (03/12/2026, 00:29 ICT)

**Trạng thái hiện hành:** P0–P6 cấu hình cơ bản và kết nối end-to-end đạt; chưa đóng nghiệm thu đầy đủ 3B vì chưa kiểm thử failover. Người dùng đã cấu hình đủ bảy endpoint (checklist 7/7) và cung cấp log ICMP từ cả bảy nguồn. Không thay đổi thiết kế, IP, VLAN hoặc port map ở mục 16.3/26.3.

### 27.1. Kết quả kiểm thử ICMP thực tế

Mỗi nguồn kiểm thử gateway riêng và sáu endpoint khác, mỗi lượt gửi bốn ICMP echo. Bảng dưới dùng kết quả lượt cuối của mỗi đích, không xóa các timeout lần đầu. Ký hiệu GW là gateway của nguồn, không phải cùng một địa chỉ cho mọi hàng.

| Nguồn | KD1 | KD2 | TC | VH | IT | NS | SRV | GW | Ca đạt cuối |
|---|---|---|---|---|---|---|---|---|---:|
| PC-A-KD1 | — | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 7/7 |
| PC-A-KD2 | 4/4 | — | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 7/7 |
| PC-A-TC | 4/4 | 4/4 | — | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 7/7 |
| PC-B-VH | 4/4 | 4/4 | 4/4 | — | 4/4 | 4/4 | 4/4 | 4/4 | 7/7 |
| PC-B-IT | 4/4 | 4/4 | 4/4 | 4/4 | — | 4/4 | 4/4 | 4/4 | 7/7 |
| PC-B-NS | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | — | 4/4 | 4/4 | 7/7 |
| SRV-HQ | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | — | 4/4 | 7/7 |

- 42 ca endpoint có hướng (21 cặp hai chiều), 7 ca gateway, tổng 49 ca duy nhất; 49/49 đạt 4/4 ở lượt cuối, 196/196 echo. Cả 7 gateway đều đạt ngay lần đầu.
- 7 ca cần retry: KD1→TC 2/4, KD1→VH 2/4, KD1→IT 3/4, KD1→NS 3/4, KD1→SRV 3/4, KD2→TC 3/4, TC→SRV 3/4. Tất cả retry đạt 4/4. Lượt đầu của 49 ca: 187/196; toàn bộ log gồm cả retry: 215/224, 56 lượt ping. Không báo cáo 0% loss cho toàn bộ log ban đầu. Mẫu timeout phù hợp ARP cold cache nhiều chặng và có thể liên quan đường ECMP khác nhau; chưa capture xác nhận nguyên nhân.
- TTL quan sát: gateway 255, KD1/KD2 cùng VLAN 128, liên VLAN cùng khu 127, khác khu 125; phù hợp chuyển tiếp L3 qua kiến trúc HQ. Không suy ra chính xác đường từng gói hoặc đo hiệu năng thật chỉ từ TTL/RTT Packet Tracer.
- Chứng minh kết nối ICMP cùng VLAN, liên VLAN, liên khu và server hai chiều ở trạng thái bình thường. Không chứng minh dịch vụ ứng dụng, DHCP, DNS, Voice/Management traffic, ACL hoặc độ sẵn sàng khi lỗi. Hai file P6 mới và output `show vlan brief`/`show interfaces trunk` sau P6 chưa được thu trực tiếp; IP/mask từng PC không có ảnh ipconfig riêng, nhưng các ca ICMP đúng địa chỉ đã đạt.

### 27.2. Tiến độ và việc còn thiếu

| Hạng mục | Trạng thái hiện hành |
|---|---|
| 0–2 | Thiết kế hoàn thành |
| 3A | HQ topology 15 thiết bị, 22 dây, port map xác nhận |
| 3B P0–P6 | Đã triển khai cấu hình cơ bản; baseline ICMP đạt |
| 3B failover | Chưa kiểm thử, chưa đóng nghiệm thu đầy đủ |
| 3C | Chưa dựng chi nhánh |
| 3D | Chưa dựng WAN/ISP, BGP/NAT |
| 3E | VPN site-to-site, remote/MFA chưa triển khai; chưa xác minh tính năng simulator |
| 3F | Dịch vụ, thoại, ACL/QoS chưa triển khai |
| 4–5 | Kiểm thử tích hợp và hoàn thiện báo cáo/slide còn lại |

### 27.3. Ưu tiên deadline (đề xuất, không thay đổi yêu cầu đề bài)

- Lưu running-config của 8 switch ở trạng thái bình thường (`copy running-config startup-config`), lưu file .pkt và Save As checkpoint `NT113_Moc03B_HQ_Baseline.pkt`. Chưa xác nhận đã lưu. Không thay đổi cấu hình HQ đang chạy để thử nghiệm công nghệ khác.
- Có thể dời các ca failover còn lại sang Mốc 4 nếu thiếu thời gian, giữ trạng thái chưa kiểm thử; không tuyên bố 3B nghiệm thu toàn bộ. Ca đại diện tích hợp ưu tiên: mất HQ-DA1 (tắt nguồn trong bản sao .pkt), kiểm tra HSRP VLAN10/60/70 chuyển DA2, STP VLAN10 đổi root port, OSPF mất neighbor DA1 và ping KD1→VH/SRV phục hồi sau hội tụ; khôi phục, kiểm tra lại. Một ca tích hợp không thay thế tất cả ca failover độc lập/đo hội tụ. Tracking nâng cao vẫn chưa kiểm thử.
- Cho Codex chuẩn bị offline 3C và sơ đồ/cấu hình nền 3D theo đúng mục 3/5/6; ba chi nhánh dùng một mẫu, thay x=20/30/40; giữ VLAN10/20/60/80 và khối /22, /30 Edge–Collapsed Core và loopback đã quy hoạch. Đề xuất mô hình đại diện tối giản: mỗi branch 1 Edge, 1 L3, 1 Access và 2 PC (VLAN10/20), để bổ sung IP Phone sau; đây là lựa chọn mô phỏng đề xuất, không thay quy mô thực tế. Chưa xác minh model/cổng và chưa có CDP; không coi mapping đề xuất là thực tế. Chuẩn bị bảng nối dây, IP, cấu hình theo phase, validator và checklist kiểm thử. Tách 3C khỏi 3D, không yêu cầu VPN để thử LAN cục bộ.
- WAN HQ Edge cần đủ 4 interface L3 độc lập (hai Core, hai ISP); Codex đề xuất model/module và checklist xác minh trên PT, không tự giả định hỗ trợ. WAN underlay cần reachability giữa peer, kiểm tra đường chính/phụ trước VPN. Giữ BGP/OSPF/NAT/IPsec trong thiết kế, không tuyên bố có BGP/SSL VPN/IKEv2/VTI/2FA khi chưa thử. Nếu thiếu tính năng PT, ghi rõ giới hạn và đề xuất phương án tương thích, không thay đổi kiến trúc âm thầm. Chỉ chuẩn bị offline, chờ người dùng xác nhận topology/cổng trước khi dùng cấu hình cố định.
- Không làm lại bài học dài theo từng phase trong lúc deadline; gom phase theo nhóm có điểm dừng kiểm tra, vẫn lưu backup và không paste mù. Không cần kiểm tra full-mesh 49 ca ở mọi branch; thử đại diện từng VLAN/gateway, liên VLAN, đến HQ và chiều ngược lại khi WAN/VPN sẵn sàng. Không bỏ kiểm thử yêu cầu bắt buộc; các phần chưa hoàn thành phải ghi minh bạch.

### 27.4. Bàn giao Claude/Codex

- Claude: bổ sung kết quả HQ baseline theo mục 27.1, dùng 49/49 ca cuối, 196/196 echo cuối, 7 ca có timeout ban đầu và retry thành công. Có thể tổng hợp với HSRP/OSPF/STP ở mục 25–26; không ghi failover, WAN/VPN, dịch vụ, chi nhánh đã chạy. Slide dùng sơ đồ minh họa có nhãn và ảnh thật khi người dùng cung cấp. Không đánh đồng kết quả Python với runtime.
- Codex: đọc mục 27 trước, không sửa bộ HQ đang hoạt động nếu chưa có lỗi cụ thể. Chuẩn bị 3C/3D offline trong thư mục riêng; không chỉnh .pkt, Word, không Git. Không bịa số assertion hay kết quả IOS. Chỉ báo kết quả validator thật và các giả định/model cần xác minh.

**Changelog:** kế thừa nguyên văn mục 0–26 (ngoại trừ header trạng thái), thêm bằng chứng ICMP P6, thống kê retry, trạng thái baseline HQ và kế hoạch ưu tiên deadline. Chưa xác minh failover hoặc hoàn tất WAN/branch/VPN/dịch vụ. Không thay đổi thiết kế.


## 28. Checkpoint 3C — LAN ba chi nhánh (03/12/2026, 09:11 ICT)

**Trạng thái hiện hành:** 3C đạt kiểm thử kết nối LAN cơ bản. Bốn site độc lập, chưa nối WAN. Giữ nguyên các thiết kế và kết quả HQ tại mục 25–27; phần failover HQ vẫn chưa kiểm thử. Mô phỏng hiện có 30 thiết bị, 34 liên kết theo ảnh topology và kế hoạch đã triển khai (HQ 15/22; mỗi branch 5/4). Không đánh đồng quy mô mô phỏng với 2.000 nhân viên thật.

### 28.1. Mapping và IP đã triển khai

Mỗi chi nhánh dùng Cisco 2911 (BRn-E), 3560-24PS (BRn-CC), 2960-24TT (BRn-AS), BRn-PC10, BRn-PC20. Tên Access chính thức là AS, không phải A1. Port map 3C từ Codex và ảnh topology phù hợp với log vận hành; không tuyên bố đã thu CDP từng dây.

| Kết nối mỗi branch | Cổng A | Cổng B | Loại |
|---|---|---|---|
| Edge–CC | Gi0/0 | Gi0/1 | Routed port, copper straight-through |
| CC–AS | Fa0/1 | Fa0/1 | Trunk 802.1Q, copper cross-over |
| AS–PC10 | Fa0/2 | Fa0 | Access VLAN10, straight-through |
| AS–PC20 | Fa0/3 | Fa0 | Access VLAN20, straight-through |

| Branch | Edge Gi0/0 | CC Gi0/1 | Loopback Edge | Loopback CC |
|---|---|---|---|---|
| BR1 | 10.100.1.1/30 | 10.100.1.2/30 | 10.100.2.11/32 | 10.100.2.12/32 |
| BR2 | 10.100.1.5/30 | 10.100.1.6/30 | 10.100.2.21/32 | 10.100.2.22/32 |
| BR3 | 10.100.1.9/30 | 10.100.1.10/30 | 10.100.2.31/32 | 10.100.2.32/32 |

VLAN/subnet theo x=20,30,40 tương ứng BR1/2/3:

| VLAN | Tên IOS | Subnet | SVI gateway | Endpoint đại diện |
|---|---|---|---|---|
| 10 | BR_VLAN10 | 10.x.0.0/24 | 10.x.0.1 | 10.x.0.10/24 |
| 20 | BR_VLAN20 | 10.x.1.0/25 | 10.x.1.1 | 10.x.1.10/25 |
| 60 | BR_VLAN60 | 10.x.2.0/24 | 10.x.2.1 | Chưa có IP phone |
| 80 | BR_VLAN80 | 10.x.1.128/26 | 10.x.1.129 | Chưa thử quản trị |

PC dùng IP tĩnh, gateway SVI tương ứng; chưa DHCP. Log định tuyến xác nhận prefix/mask và SVI; chưa thu ipconfig từng PC.

### 28.2. Bằng chứng runtime

Nguồn: log BR1 ngày 03/12 và file `Văn bản đã dán (1)(5).txt` (431 dòng), ảnh ping BR1 `image(20261203-014653).png`, `image(20261203-014739).png`; BR2/3 `image(20261203-020852).png`, `image(20261203-020946).webp`, `image(20261203-021048).png`, `image(20261203-021124).webp`.

- Cả 3 CC và 3 AS có VLAN10/20/60/80 active. Trunk Fa0/1 ở cả 6 đầu, native VLAN1, allowed/active/forwarding 10,20,60,80. AS Fa0/2 VLAN10, Fa0/3 VLAN20 đúng cả ba site.
- 12/12 SVI trên CC up/up, cả 3 uplink Gi0/1 up/up. 3 adjacency OSPF FULL (6 dòng hai đầu): CC thấy Edge FULL/BDR, Edge thấy CC FULL/DR. Mỗi Edge học đúng 4 VLAN subnet và loopback CC qua OSPF [110/2], next hop là CC Gi0/1. Mỗi Edge báo 8 subnet gồm cả local /32. Chưa default route, đúng phạm vi 3C. BR1 có log RSTP đầy đủ, CC root bốn VLAN với base priority 24576, AS uplink root forwarding. BR2/3 chưa thu show spanning-tree riêng; forwarding được xác nhận qua trunk.

| Nguồn | Gateway riêng | PC còn lại | Loopback Edge | Ca đạt cuối |
|---|---|---|---|---|
| BR1-PC10 | 4/4 | 4/4 | 4/4 | 3/3 |
| BR1-PC20 | 4/4 | 4/4 | 4/4 | 3/3 |
| BR2-PC10 | 4/4 | 4/4 | 4/4 | 3/3 |
| BR2-PC20 | 4/4 | 4/4 | 4/4 | 3/3 |
| BR3-PC10 | 4/4 | 4/4 | 4/4 | 3/3 |
| BR3-PC20 | 4/4 | 4/4 | 4/4 | 3/3 |

18/18 ca cuối, 72/72 echo cuối. BR1-PC10 và BR2-PC10 ping liên VLAN lần đầu 3/4, retry 4/4; BR3-PC10 lần đầu timeout 0/1 rồi Ctrl+C, retry 4/4. Không diễn giải 0/1 thành mất 4 gói. Tổng các lượt gồm retry: 78/81 echo; nguyên nhân timeout phù hợp ARP nhưng chưa capture. TTL gateway 255, liên VLAN 127, Edge loopback 254. Không suy ra hiệu năng thực tế từ RTT mô phỏng.

Tổng HQ + branches: 67/67 ca LAN đạt ở lượt cuối, 268/268 echo cuối; không có ca liên site. 12 adjacency FULL nội bộ (9 HQ + 3 branch), 22 subnet VLAN được quảng bá nội bộ theo từng site (10 HQ + 12 branch), không phải 22 subnet hiện có thể đi tới từ mọi site.

### 28.3. Workflow triển khai và giới hạn

- Codex báo 3C/3D offline: 9 file CLI branch, 11 file WAN/delta ban đầu; 2.995 assertions PASS. GUI native pipe unavailable sau reset; đã dừng, không cần PyAutoGUI. PoC riêng trên PT 8.2.2, 2911: Running Config Merge nhập hostname, G0/0, loopback, OSPF; ping loopback 5/5, chưa nối dây lúc PoC. Cấu hình branch thực tế sau Merge cho thấy 2911, 3560, 2960 dùng được cho bộ LAN này. Không xác nhận mọi loại lệnh Merge hoặc mọi tính năng IOS đều hỗ trợ; chưa biết người dùng có cần VLAN CLI fallback trong quá trình nạp hay không.
- Codex báo tạo 9 Merge 3C, 6 VLAN CLI fallback, 20 Merge 3D, giữ 42 file CLI/check cũ không đổi. Validator Merge 3.246 assertions, 1 lỗi bảo vệ vì hash lịch sử của `topology/NT113_Moc03B_HQ_LAN.pkt` khác; phần cấu hình PASS theo Codex, tổng validator FAIL. Không xác định nguyên nhân, không bỏ qua/đổi baseline tùy tiện. Không coi các số assertion là kiểm thử runtime.
- `configs/branches/3c/merge/proposed/` là bộ file đã dùng theo hướng dẫn; `configs/wan/3d/merge/README.md` là hướng dẫn WAN mới, chưa được Jarvis đọc trực tiếp. Cần port map WAN, model/module, capability gate và README trước khi nối dây/áp delta. Không tự suy đoán interface. Giữ hai delta HQ riêng, không merge nguyên cấu hình mới vào Core đang chạy.

### 28.4. Mốc 3D — việc tiếp theo

1. Lưu startup-config trên 9 thiết bị branch; Save As checkpoint `NT113_Moc03C_LAN_Baseline.pkt` (tên đề xuất), giữ HQ baseline riêng. Tạo bản làm việc `NT113_Moc03D_WAN.pkt`. Chưa xác nhận đã lưu.
2. Đọc bộ 3D thực tế: `configs/wan/3d/merge/README.md`, `configs/wan/3d/CAPABILITY_GATE.md`, port map và bảng thiết bị/IP tương ứng. Codex đề xuất HQ Edge có hai Ethernet tới Core và hai serial tới ISP, cần kiểm tra router/model/module và cổng thực. Chưa dựng WAN.
3. Dựng vật lý WAN theo port map; xác nhận module và Serial DCE (ISP phía DCE, clock rate đúng sau show controllers). Kiểm tra underlay và HQ Edge–Core OSPF, eBGP HQ–ISP, route policy/default route, NAT/PAT theo capability gate. Không quảng bá private LAN ra ISP; không tuyên bố kết nối LAN liên site qua WAN public trước VPN. Kiểm tra WAN peer reachability và Internet đại diện, sau đó 3E IPsec. Không áp tất cả file 3D cùng lúc.
4. BGP/NAT route-map, upstream tracking, VPN pinning, VTI/IKEv2 và SSL VPN/2FA chưa kiểm chứng khả năng PT; nếu thiếu thì ghi rõ và chọn giải pháp tương thích có đối chiếu yêu cầu. Failover, IP Phone, PoE, IP-PBX, ACL và dịch vụ vẫn chưa kiểm thử. Không bỏ yêu cầu gốc.

### 28.5. Bàn giao Claude/Codex

- Claude: cập nhật slide cũ, không làm lại thiết kế. Thêm sơ đồ Collapsed Core và kết quả 3C, bảng 3/3 site, 12/12 SVI, 3/3 adjacency, 18/18 ca cuối (72/72 echo cuối), 67/67 tổng ca LAN nội bộ. Chưa kết nối bốn site qua WAN. HSRP/STP/OSPF failover HQ chưa kiểm thử. Không ghi kết quả WAN/VPN/VoIP/2FA giả. Dùng ảnh thật hoặc sơ đồ minh họa có nhãn.
- Codex: không sinh lại 3C, không sửa HQ, không chỉnh .pkt/Word hoặc Git; ưu tiên hướng dẫn 3D dựa vào file hiện có và mapping/capability thực. Chưa cần phát triển automation GUI. Giữ lỗi hash minh bạch.

**Changelog:** cập nhật header, giữ nguyên toàn bộ phần nội dung lịch sử của P6, thêm mục 28 về Merge, 3C runtime, giới hạn và bước 3D; không sửa thiết kế/IP gốc.

---

## 29. Checkpoint 3D — WAN underlay, BGP fallback, NAT/PAT và Internet chi nhánh (09/12/2026, 18:49 ICT)

**ĐÂY LÀ TRẠNG THÁI HIỆN HÀNH, ưu tiên hơn mọi trạng thái lịch sử trong mục 0–28.** D0–D1 hoàn thành; D2 đạt BGP một peer theo fallback; D3 cấu hình NAT/PAT 4/4 Edge, hoạt động được xác nhận ở 3 chi nhánh; D4 chi nhánh đạt 12/12 ca ping Internet giả lập. HQ Edge chưa được nối xuống hai Core, chưa kiểm thử NAT/Internet từ PC HQ, chưa nghiệm thu toàn bộ 3D. Chưa triển khai VPN, chưa kiểm thử failover LAN/WAN, chưa triển khai SSL VPN/2FA, dịch vụ thoại và bảo mật đầy đủ. Giữ nguyên các kết quả LAN và thiết kế gốc ở mục 0–28.

### 29.1. Tóm tắt hiện hành cho Claude và Codex

| Mốc | Trạng thái | Bằng chứng/giới hạn |
|---|---|---|
| 0–2 | Thiết kế trên giấy hoàn thành | Giữ kiến trúc 2.000 nhân viên, HQ ba lớp, ba branch collapsed core, dual ISP, VPN, thoại, MFA |
| 3A–3B | LAN HQ đạt baseline | 49/49 ca cuối, 196/196 ICMP; HSRP/STP phân vai đúng, 9 adjacency OSPF FULL; chưa thử failover |
| 3C | LAN ba chi nhánh đạt baseline | 18/18 ca cuối, 72/72 ICMP; 12 SVI up/up, 3 adjacency FULL |
| 3D/D0 | Hoàn thành phần cứng, dây và khảo sát CLI | 6 Cisco 2911, 7 HWIC-2T, 5 đầu DCE đã xác nhận |
| 3D/D1 | PASS underlay | 6/6 link up/up, 30/30 ICMP lần cuối; các link HQ Core chưa nối |
| 3D/D2 | PASS theo fallback | HQ học default từ ISP1 bằng eBGP; chưa có BGP Dual-ISP hoạt động |
| 3D/D3 | PASS cấu hình 4 Edge; runtime 3 branch | PAT bằng ACL tên + Serial overload; HQ PAT chưa thử |
| 3D/D4 | PASS tại ba chi nhánh | 3 static default trên CC, OSPF FULL, 6 PC x 2 đích, 12/12 ca cuối, 48/48 ICMP; NAT counters xác nhận hoạt động |
| Tích hợp HQ Edge–Core | Chưa triển khai | Hai Gi0/2 trên Core dành cho HQ-E, cần xác minh và áp delta riêng |
| 3E | Chưa triển khai | VPN site-to-site, remote access, 2FA; capability gate riêng |
| 3F / 4–5 | Chưa hoàn thành | Dịch vụ, thoại, ACL/QoS, failover, kiểm thử tích hợp và báo cáo cuối |

Số lượng topology đại diện hiện tại tính theo baseline 3C + phần WAN người dùng xác nhận: 33 thiết bị (30+3), 40 dây (34+6); dự kiến 42 dây sau khi nối thêm hai link HQ-E–Core. Đây là số đếm theo mapping, chưa có ảnh tổng thể mới nhất để đếm độc lập. Không nhầm với số thiết bị thiết kế cho 2.000 người.

### 29.2. D0 — phần cứng, port map và capability gate thực tế (03/12)

Ban đầu ISP1/ISP2/HQ-E bị chọn nhầm 2901, đã thay bằng 2911 trước khi nạp WAN. BR3-E cũng đã được thay đúng 2911, log OSPF/LAN sau đó xác nhận hoạt động. Cả 6 router đều Cisco 2911; ISP1 có hai HWIC-2T tại slot 2/3 (theo tên interface quan sát), năm router còn lại mỗi router một module tại slot 3. Tổng 7 module, 14 Serial; sử dụng 10 đầu Serial. Tên interface dưới đây thay thế mapping Serial cũ trong kế hoạch/ZIP trước remap.

| Đầu A (DCE đối với Serial) | Interface / IP | Đầu B | Interface / IP | Subnet / loại cáp |
|---|---|---|---|---|
| ISP1 | S0/2/0 192.0.2.1 | HQ-E | S0/3/0 192.0.2.2 | 192.0.2.0/30, Serial |
| ISP2 | S0/3/0 198.51.100.1 | HQ-E | S0/3/1 198.51.100.2 | 198.51.100.0/30, Serial |
| ISP1 | S0/2/1 203.0.113.1 | BR1-E | S0/3/0 203.0.113.2 | 203.0.113.0/30, Serial |
| ISP1 | S0/3/0 203.0.113.5 | BR2-E | S0/3/0 203.0.113.6 | 203.0.113.4/30, Serial |
| ISP1 | S0/3/1 203.0.113.9 | BR3-E | S0/3/0 203.0.113.10 | 203.0.113.8/30, Serial |
| ISP1 | Gi0/0 198.18.0.1 | ISP2 | Gi0/0 198.18.0.2 | 198.18.0.0/30, copper crossover |

ISP1 Loopback100 198.18.1.1/32; ISP2 Loopback100 198.18.2.1/32 là hai đích ICMP Internet **giả lập**, không phải Internet công cộng thật; ASN 65001, 65002. HQ-E AS65000, Loopback0 10.100.2.7/32. Người dùng xác nhận 5/5 `show controllers serial` phía ISP là DCE V.35; không thu nguyên văn clock rate từng cổng. Serial dự phòng S0/3/1 trên mỗi branch không sử dụng; trạng thái admin shutdown không đồng nhất (BR3 shutdown; BR1/2 không có shutdown trong running-config), nhưng không nối dây, không có IP. Không tự sửa nếu chưa cần.

PoC Cisco 2911, PT 8.2.2, CLI thực tế:

| Cú pháp | Kết quả |
|---|---|
| router bgp 65000; neighbor 192.0.2.1 remote-as 65001 | Nhận |
| neighbor ... prefix-list; neighbor ... route-map | Không nhận |
| ip prefix-list; route-map TEST permit 10 | Không nhận |
| ip nat inside source route-map | Không nhận |
| ip nat inside source list ? | Nhận ACL số và ACL tên |
| ip nat inside source list 1 interface GigabitEthernet0/0 overload | Nhận lệnh |

Không thử `set local-preference`, `match interface` vì không vào được route-map; không khẳng định mọi biến thể ưu tiên BGP đều không hỗ trợ. Lệnh `?` giữ phần dòng lệnh đã gõ; Ctrl+U trước khi thử lệnh khác. Một lần NAT list bị ghép nhầm sau lệnh route-map, đã thử lại hợp lệ và PASS. Chưa kiểm tra khả năng VPN tại D0. PoC không phải cấu hình production.

### 29.3. Codex offline và bộ Merge hiện hành

Codex báo ngày 03/12: sửa model/generator/validator, `planning/3cd_plan.json`, các README/checklist/capability; sinh lại toàn bộ CLI và 20 Merge 3D theo mapping Serial thật. Validator 3.460 assertions, 1 lỗi hash lịch sử `NT113_Moc03B_HQ_LAN.pkt`; phần cấu hình PASS theo Codex, tổng validator không PASS hoàn toàn. 73 file LAN/HQ/topology/baseline không đổi trong lần cập nhật theo báo cáo. Không tự sửa hash; chưa xác định nguyên nhân. Sau capability gate đã chuyển D2/D3 sang fallback; lần bổ sung kết quả PAT sửa 4 file tài liệu/plan, không sinh lại cấu hình, không chạy lại toàn validator. Không coi báo cáo Codex hoặc ZIP cũ là bản xác nhận cấu hình runtime mới; các kết quả runtime dưới đây lấy từ log người dùng ngày 09/12.

Workspace `D:\NT113_Workspace`, đường dẫn gốc `configs/wan/3d/merge/`. 17 file theo thứ tự Codex cung cấp và người dùng triển khai:

| Phase | Thư mục con | File (theo thứ tự) |
|---|---|---|
| D1 | module_gated | ISP1-D1.txt; ISP2-D1.txt; HQ-E-D1.txt; BR1-E-WAN-D1.txt; BR2-E-WAN-D1.txt; BR3-E-WAN-D1.txt |
| D2 | capability_gated | ISP1-D2.txt; ISP2-D2.txt; HQ-E-D2.txt |
| D3 | capability_gated | HQ-E-D3.txt; BR1-E-WAN-D3.txt; BR2-E-WAN-D3.txt; BR3-E-WAN-D3.txt |
| D4 | routing_gated | BR1-CC-DEFAULT-D4.txt; BR2-CC-DEFAULT-D4.txt; BR3-CC-DEFAULT-D4.txt; HQ-E-D4.txt |

Không nhập lại `HQ-E-PAT-ISP1-ONLY-D3COMPAT.txt` vì fallback đã nằm trong HQ-E-D3. 17 thao tác Merge được báo/đánh dấu đã làm, log xác nhận phần D1–D3 và 3 CC D4; chưa thu running-config HQ-E sau D4 để kiểm chứng riêng delta đó. Chưa có xác nhận startup-config hay các file backup D1/D2/D3 thực sự được lưu; cần lưu trước tích hợp.

### 29.4. D1 — bằng chứng WAN underlay ngày 09/12

Cả 6 router đã nạp IP đúng port map. Log ISP1/ISP2 ban đầu còn down do các đầu xa chưa được Merge; log cuối ISP1 5/5 interface dùng WAN up/up, ISP2 2/2, HQ-E 2/2 Serial, BR1/2/3 3/3 Serial. OSPF tại branch giữ FULL sau merge. HQ-E Gi0/0 và Gi0/1 đã có IP nhưng up/down do chưa nối Core; không tính vào sáu link WAN.

| Nguồn | Đích ping | Kết quả cuối |
|---|---|---|
| ISP1 | 192.0.2.2 (HQ-E) | 5/5 |
| ISP1 | 203.0.113.2 (BR1-E) | 5/5 |
| ISP1 | 203.0.113.6 (BR2-E) | 5/5 |
| ISP1 | 203.0.113.10 (BR3-E) | 5/5 |
| ISP1 | 198.18.0.2 (ISP2) | 5/5 |
| ISP2 | 198.51.100.2 (HQ-E) | 5/5 |

6/6 ca đạt cuối, 30/30 gói cuối; ISP1→ISP2 lần đầu 4/5, retry 5/5, tổng gồm lượt đầu 34/35. Có thể do ARP cold cache, không có capture xác nhận. Không đồng nhất peer ping trực tiếp với full-mesh WAN/VPN reachability.

### 29.5. D2 — BGP thực nghiệm và sai khác thiết kế

| Router | AS | Router ID | Kết quả |
|---|---:|---|---|
| ISP1 | 65001 | 198.18.1.1 | Neighbor HQ 192.0.2.2, có message trao đổi; quảng bá default |
| ISP2 | 65002 | 198.18.2.1 | Có cấu hình neighbor 198.51.100.2, MsgRcvd/MsgSent 0/0, bảng BGP trống |
| HQ-E | 65000 | 10.100.2.7 | Chỉ neighbor ISP1 192.0.2.1, nhận default; BGP table có một entry |

Bằng chứng HQ-E: `*> 0.0.0.0/0 192.0.2.1 ... 65001 i` và `B* 0.0.0.0/0 [20/0] via 192.0.2.1`. Gateway of last resort là ISP1. Cột State/PfxRcd hiển thị 4 trên cả ISP2 dù 0 messages và BGP table trống, không dùng số này để tuyên bố nhận 4 prefix hay session ISP2 Established. ISP1/ISP2 có default Null0, static route tới loopback ISP còn lại và các WAN subnet phù hợp; ISP2 có route đến 3 WAN branch qua ISP1. Không thấy route private LAN trong bảng ISP được gửi; chưa thử route leak dưới mọi tình huống.

Giữ yêu cầu thiết kế HQ hai ISP nhưng mô phỏng hiện chỉ một peer eBGP có hoạt động. Không có local preference qua route-map, prefix filtering như thiết kế; chưa có định tuyến failover BGP giữa hai ISP. Không kết luận BGP hai peer là bất khả thi chỉ vì thiếu route-map, nhưng không bật peer thứ hai tùy tiện khi chưa đánh giá nguy cơ transit/tái quảng bá. PAT fallback một ISP cũng không tự failover. ISP2 vẫn là link vật lý và đích giả lập truy cập được qua ISP1. Cần ghi rõ khác biệt với yêu cầu gốc và xác minh phương án cải thiện hoặc xin giảng viên chấp thuận giới hạn.

### 29.6. D3 — cấu hình NAT/PAT đã quan sát trực tiếp

| Edge | NAT inside | NAT outside | PAT interface / IP | ACL nguồn |
|---|---|---|---|---|
| HQ-E | Gi0/0, Gi0/1 | S0/3/0, S0/3/1 | S0/3/0 — 192.0.2.2 | NAT_HQ 10.10.0.0/19 |
| BR1-E | Gi0/0 | S0/3/0 | S0/3/0 — 203.0.113.2 | NAT_BRANCH 10.20.0.0/22 |
| BR2-E | Gi0/0 | S0/3/0 | S0/3/0 — 203.0.113.6 | NAT_BRANCH 10.30.0.0/22 |
| BR3-E | Gi0/0 | S0/3/0 | S0/3/0 — 203.0.113.10 | NAT_BRANCH 10.40.0.0/22 |

Running-config có `ip nat inside source list NAT_HQ interface Serial0/3/0 overload` hoặc NAT_BRANCH. ACL extended: deny ip từ khối nguồn site đến 10/8, 172.16/12, 192.168/16; permit ip từ khối nguồn site any. Deny trong ACL NAT là miễn dịch địa chỉ, không phải firewall chặn gói. Null0 AD254 cho ba dải private trên cả 4 Edge. Branch có static default tới ISP1 (.1/.5/.9 tương ứng), và route /32 Null0 AD254 cho 192.0.2.2, 198.51.100.2; các tuyến /32 này đang chặn truy cập tới peer HQ khi chưa có tuyến cụ thể thay thế, cần xử lý có kiểm chứng trước IPsec (không tự xóa blanket). Null0 không phải firewall. HQ-E có OSPF process 1, RID .7, passive Loopback0, network 10.100.0.36/30 và .40/30 area 0. HQ-E `no ip cef`, BR3-E `no ip cef`, BR1/2 `ip cef`; chưa có bằng chứng cần thay đổi.

Trước D4, NAT statistics 0 active translations cả 4; HQ hits 0/misses 21, ba branch hits/misses 0. Dynamic mappings trống dù cấu hình overload tồn tại. Không dùng output này để tuyên bố lỗi hoặc NAT runtime đạt. Sau D4 bằng chứng riêng ở mục 29.7.

### 29.7. D4 — Internet chi nhánh và NAT runtime (09/12, 18:49 ICT)

Ba Collapsed Core có `S* 0.0.0.0/0 [1/0]` qua Edge cục bộ: BR1-CC 10.100.1.1; BR2-CC 10.100.1.5; BR3-CC 10.100.1.9. Mỗi CC giữ đủ 4 connected VLAN và transit /30, OSPF loopback Edge, neighbor FULL/BDR. HQ-E-D4 được đánh dấu Merge, nhưng chưa có running-config sau D4, chưa có Core adjacency HQ-E.

Kết quả 6 ảnh PC do người dùng gửi ngày 09/12:

| PC | IP theo baseline | Ping 198.18.1.1 | Ping 198.18.2.1 |
|---|---|---|---|
| BR1-PC10 | 10.20.0.10 | 4/4 | 4/4 (retry) |
| BR1-PC20 | 10.20.1.10 | 4/4 | 4/4 |
| BR2-PC10 | 10.30.0.10 | 4/4 | 4/4 |
| BR2-PC20 | 10.30.1.10 | 4/4 | 4/4 |
| BR3-PC10 | 10.40.0.10 | 4/4 | 4/4 |
| BR3-PC20 | 10.40.1.10 | 4/4 | 4/4 |

12/12 ca cuối, 48/48 gói cuối, 0% loss cuối. BR1-PC10 ping ISP2 ban đầu 0/1 rồi Ctrl+C, retry 4/4; tổng gồm lần ngắt 48/49. BR3-PC10 gõ thiếu `ping` một lần, Invalid Command, không tính là gói mất. TTL 253 tới ISP1 và 252 tới ISP2, phù hợp thêm một hop qua ISP1. RTT chỉ là simulator, không đại diện SLA. ISP2 loopback reachable qua ISP1, không phải kiểm thử dự phòng ISP2 ở HQ. Chưa test HTTP/DNS hoặc Internet thật.

| Router | Hits | Misses | Expired translations | ACL permit matches | Active lúc xem |
|---|---:|---:|---:|---:|---:|
| BR1-E | 16 | 17 | 17 | 34 | 0 |
| BR2-E | 16 | 16 | 16 | 32 | 0 |
| BR3-E | 16 | 16 | 16 | 32 | 0 |
| Tổng | 48 | 49 | 49 | 98 | 0 |

Trước test 3 branch counters đều 0, sau test tăng như bảng. Ping thành công cùng hits/expired và ACL matches là bằng chứng runtime PAT hoạt động ở cả 3 branch; bảng trống vì các bản ghi đã hết hạn tại thời điểm đọc. Misses không đồng nghĩa packet loss; không tuyên bố một translation cho mỗi kết nối ứng dụng hoặc suy ra số lượng người dùng. Chưa có ảnh entry đang active cụ thể. Muốn bổ sung evidence, ping liên tục (`ping -t` nếu PT PC hỗ trợ) hoặc lặp ping rồi xem `show ip nat translations` ngay, có thể dùng Simulation mode để kiểm tra IP source trước/sau Edge. Không cần sửa NAT vì bảng trống. HQ PAT chưa kiểm thử.

### 29.8. Việc tiếp theo — hoàn tất tích hợp HQ trước VPN

1. Lưu startup-config của các thiết bị vừa cấu hình, lưu file làm việc và Save As checkpoint riêng (đề xuất `NT113_Moc03D_Branch_Internet_Baseline.pkt`), giữ HQ/3C baseline. Chưa có xác nhận lưu, không ghi là đã lưu. Không sửa hash lịch sử.
2. Xác nhận hai cổng Gi0/2 trên HQ-C1/HQ-C2 còn trống, đọc đúng delta HQ trong bộ cấu hình hiện hành từ Codex. Không nhập lại nguyên bộ LAN. Mapping dự kiến: HQ-E Gi0/0 10.100.0.37/30 ↔ HQ-C1 Gi0/2 10.100.0.38/30; HQ-E Gi0/1 10.100.0.41/30 ↔ HQ-C2 Gi0/2 10.100.0.42/30, dây thẳng. IP phía HQ-E đã quan sát; IP phía Core là thiết kế cần xác nhận trước merge. Cấu hình routed port, OSPF Area 0 theo delta hiện có; không bịa tên file delta chưa đọc phiên bản mới.
3. Kiểm tra 2 link up/up, ping peer /30, HQ-E có 2 OSPF neighbor FULL, C1/C2 dự kiến mỗi Core thêm 1 neighbor (6 thay vì 5), HQ-E học 10 VLAN HQ; giữ các adjacency cũ. Kiểm tra default route OSPF conditional (`default-information originate` hoặc cấu hình tương thích trong HQ-E-D4), route trên Core/Distribution, không tự quảng bá default vô điều kiện hay redistribute toàn bộ BGP. Kiểm tra LAN HQ còn hoạt động.
4. Từ 6 PC HQ (và server nếu phù hợp), ping 198.18.1.1 và 198.18.2.1, ghi đủ kết quả; kiểm tra NAT stats/hits/ACL và translations ngay sau traffic. Chưa tuyên bố HQ Internet PASS trước log. Khi cả phần này đạt, lưu checkpoint 3D mới. Có thể kiểm thử failover sau trên bản sao, nhưng chưa được đánh dấu đã đạt.
5. Trước 3E, kiểm tra capability VPN riêng (IKEv2/VTI, policy-based IPsec/crypto map hoặc GRE over IPsec nếu cần và được hỗ trợ); xác minh security license/cú pháp thực tế. Kiểm tra đường tới peer HQ qua từng ISP, /32 Null0 fallback và tuyến cụ thể phù hợp để tránh recursive routing/tunnel leak. Không bypass VPN bằng routing private trực tiếp qua ISP. Không tự chọn fallback hoặc tuyên bố mã hóa trước bằng chứng SA và counters. Ghi rõ giới hạn nếu simulator không đáp ứng yêu cầu gốc.

### 29.9. Bàn giao Claude — cập nhật slide hiện có

- Dùng toàn bộ file này làm context tích lũy; mục 29 ưu tiên trạng thái mới nhất. Giữ phần thiết kế và LAN cũ, không làm lại deck từ đầu. Bổ sung sơ đồ WAN với 3 router mới, hai ISP, 5 serial + 1 Ethernet inter-ISP, phân biệt đường HQ–Core chưa nối. Thêm bảng ASN/IP nếu cần.
- Bổ sung kết quả D1 6/6 link, 30/30 ICMP cuối; D2 default BGP ISP1; D3 PAT 4/4 cấu hình, 3/3 branch runtime; D4 6 PC, 12/12 ca, 48/48 ICMP cuối. Có thể gom thành 2–3 slide tùy deck. Dùng bảng NAT counters (48 hits, 49 expired, 98 ACL permit matches tổng) thay cho ảnh active translation không có. Không dựng output CLI giả. Ghi chú retry thực tế.
- Tách thiết kế Dual-ISP và hiện trạng fallback: hai uplink vật lý HQ nhưng chỉ BGP ISP1 hoạt động, NAT chỉ ISP1; không ghi failover PASS, không ghi VPN/IPsec đã chạy. Internet giả lập là loopback ISP, không phải Internet thật; chưa có PC HQ kiểm thử. Không dùng kết quả Python 3.460 assertions làm runtime và không ghi validator 0 lỗi.
- Các slide 3E/VPN, SSL VPN/2FA, VoIP/QoS, failover là thiết kế/chưa kiểm thử; chừa chỗ bổ sung. Nếu cần ảnh topology/CLI, sử dụng ảnh thật người dùng cung cấp hoặc placeholder rõ ràng. Sơ đồ tự vẽ phải ghi là minh họa. Giữ đúng đề tài doanh nghiệp thương mại 2.000 nhân viên và quy mô mô phỏng đại diện.

### 29.10. Bàn giao Codex — chỉ làm khi người dùng yêu cầu

Không sinh lại 17 file D1–D4 hay toàn validator nếu không có lỗi mới. Đọc README/port_map/index hiện hành, xác nhận delta HQ Core trước khi triển khai, cung cấp tên file, cổng, IP và lệnh check cụ thể. Không đổi topology/IP/ASN, không sửa LAN baseline, .pkt, Word, không Git, không GUI automation, không sửa hash bảo vệ. Giữ nguyên kết quả thực tế và ghi rõ vấn đề còn mở. Không giả định có thể truy cập trực tiếp workspace từ Claude/Jarvis chat.

**Changelog 09/12/2026:** cập nhật header, giữ nguyên toàn bộ mục 0–28 như lịch sử, thêm mục 29 gồm mapping thực tế, CLI capability, D1–D4 và evidence branch NAT/Internet, giới hạn BGP fallback, kế hoạch tích hợp HQ và brief slide. Nguồn mới: ảnh model/cổng ngày 03/12, báo cáo Codex do người dùng dán ngày 03/12, log CLI và sáu ảnh ping ngày 09/12. Không sửa thiết kế gốc, không xác nhận HQ Internet/VPN/failover trước thực nghiệm.


---

## 30. Checkpoint 3D — tích hợp HQ, phục hồi OSPF default và Internet bốn địa điểm (09/12/2026, 22:14 ICT)

**Trạng thái hiện hành.** Mục này thay thế các nhận định cũ về HQ chưa nối WAN, HQ PAT chưa kiểm thử, thứ tự công việc và brief Claude ở mục 29. Các mục trước được giữ lại làm lịch sử và thiết kế. WAN cơ bản đã chạy theo fallback một ISP, không đồng nghĩa toàn bộ yêu cầu WAN đa ISP đã đạt. Còn một lượt ping KD1 → ISP2 cần ghi nhận 4/4 nếu muốn nghiệm thu 100% và cần lưu baseline. Không bịa kết quả kiểm thử.

### 30.1. Tích hợp hai Core HQ với Edge

Trước tích hợp, `show ip interface brief` trên HQ-C1/C2 xác nhận Gi0/2 unassigned/down/down; năm cổng Fa0/1–5 đang dùng đều up/up. Người dùng nối hai đường Copper Straight-Through và cấu hình delta CLI trực tiếp trên hai Core (không sinh lại LAN, không thay IP cũ). Không có file Merge delta Core mới được xác nhận. Bảng dưới là cấu hình đã thực hiện, thay cho mapping dự kiến mục 29.8:

| Liên kết | Đầu HQ-E | Đầu Core | Subnet |
|---|---|---|---|
| Edge–C1 | Gi0/0 10.100.0.37 | HQ-C1 Gi0/2 10.100.0.38 | 10.100.0.36/30 |
| Edge–C2 | Gi0/1 10.100.0.41 | HQ-C2 Gi0/2 10.100.0.42 | 10.100.0.40/30 |

Delta C1: `interface GigabitEthernet0/2`, `shutdown`, `no switchport`, `description TO_HQ-E`, `ip address 10.100.0.38 255.255.255.252`; OSPF process 1 `network 10.100.0.36 0.0.0.3 area 0`, `no passive-interface GigabitEthernet0/2`; bật `no shutdown` trên Gi0/2. C2 tương tự với IP .42 và network .40. Hai log `%LINK-5-CHANGED` và `%LINEPROTO-5-UPDOWN` xác nhận up/up. HQ-E đã có IP, NAT inside, OSPF network từ 3D. Running-config HQ-E sau D4 có `default-information originate` trong OSPF 1, xác nhận delta D4 đã được áp dụng.

- HQ-E có 2/2 neighbor FULL/BDR: RID 10.100.2.1 tại 10.100.0.38/Gi0/0 và RID 10.100.2.2 tại 10.100.0.42/Gi0/1. HQ-C1 và C2 mỗi thiết bị có 6/6 neighbor FULL, gồm 5 neighbor LAN cũ và HQ-E RID .7 mới.
- HQ-E học 10/10 subnet VLAN HQ theo OSPF; mỗi subnet có hai next-hop ECMP 10.100.0.38 và .42, AD/cost [110/3]. Các subnet đúng mục 3: 10.10.0.0/23, 2.0/23, 4.0/23, 6.0/24, 7.0/24, 8.0/22, 12.0/22, 16.0/24, 17.0/24, 18.0/24 (cùng tiền tố 10.10). HQ-E vẫn có BGP default từ ISP1, không có peer ISP2 trong running-config.
- Topology hiện 33 thiết bị, 42 liên kết vật lý theo các bảng mapping và 2 dây mới (15+15+3 thiết bị; 22+12+6+2 dây). Tổng 14 adjacency OSPF nội bộ duy nhất theo evidence tích lũy: 9 HQ LAN, 2 HQ–Edge, 3 branch. Không phải toàn bộ 14 được kiểm tra đồng thời một lượt; các log gần nhất của Core/Edge giữ các adjacency tương ứng. Chưa thử ngắt link để xác minh failover ECMP/HSRP. Đoạn log ping peer /30 ở HQ bị mất; không tự ghi kết quả ping trực tiếp chưa có, nhưng hai link có up/up và neighbor FULL hai chiều.

### 30.2. Lỗi OSPF default và cách phục hồi đã kiểm chứng

Ban đầu HQ-E có `B* 0.0.0.0/0 [20/0] via 192.0.2.1` và `default-information originate`, nhưng cả C1/C2 báo `Gateway of last resort is not set`. Kiểm tra `show ip ospf database external` trên HQ-E và C1 đều trống; do đó vấn đề quan sát được là HQ-E chưa sinh external LSA, không phải dây hay adjacency. Chưa xác định nguyên nhân gốc (có thể là cơ chế cập nhật simulator/ thứ tự import; không gọi chắc chắn là bug).

Khắc phục thực tế chỉ trên HQ-E:

```ios
enable
configure terminal
router ospf 1
no default-information originate
default-information originate
end
show ip ospf database external
```

- Sau thao tác, HQ-E có Type-5 AS External LSA, Link State ID 0.0.0.0, Advertising Router 10.100.2.7, mask /0, metric type 2, metric 1, forwarding address 0.0.0.0, external route tag 1.
- C1 kiểm tra ngay lần đầu vẫn chưa có default; các log sau đó xác nhận `O*E2 0.0.0.0/0 [110/1] via 10.100.0.37, GigabitEthernet0/2` tại C1, và tương tự qua 10.100.0.41 tại C2. Không đo thời gian hội tụ bằng timestamp simulator.
- Thử `default-information originate always` trên HQ-E bị `% Invalid input detected` tại `always`; không thay đổi cấu hình thành unconditional, không cần static route hay reset OSPF process. Giữ cơ chế originate thông thường. Chưa kiểm chứng hành vi rút default khi BGP mất hoặc sau khi reopen .pkt; bổ sung test sau trên bản sao.
- Luồng thông tin tuyến: ISP1 AS65001 → eBGP → HQ-E AS65000 → Type-5 OSPF default → Core/Distribution. Không redistribute toàn bộ BGP. PC HQ truy cập được Internet giả lập ở mục 30.3, chứng minh data plane đi qua Distribution; chưa thu routing table từng Distribution sau tích hợp.

### 30.3. Internet HQ và tổng hợp bốn site

Ảnh CMD 7 endpoint HQ do người dùng gửi ngày 09/12, khoảng 22:14. Hai đích là loopback ISP1 198.18.1.1 và ISP2 198.18.2.1. Kết quả lượt cuối có ảnh:

| Endpoint | IP theo LAN baseline | ISP1 | ISP2 |
|---|---|---:|---:|
| PC-A-KD1 | 10.10.0.10 | 4/4 retry | 3/4 (chưa có ảnh retry) |
| PC-A-KD2 | 10.10.0.11 | 4/4 retry | 4/4 |
| PC-A-TC | 10.10.2.10 | 4/4 retry | 4/4 |
| PC-B-VH | 10.10.4.10 | 4/4 retry | 4/4 |
| PC-B-IT | 10.10.6.10 | 4/4 retry | 4/4 |
| PC-B-NS | 10.10.7.10 | 4/4 retry | 4/4 |
| SRV-HQ | 10.10.16.10 | 4/4 retry | 4/4 |

Tất cả 7 endpoint có phản hồi từ cả hai đích; 14/14 ca reachability, 13/14 ca 100% cuối, 55/56 ICMP cuối (98,2%). Các ảnh cho thấy cả 7 lượt đầu ISP1 có một timeout, một số lượt bị Ctrl+C rồi retry; không tuyên bố 100% toàn bộ lượt. Có thể liên quan ARP/cache hoặc simulator, chưa xác định nguyên nhân chắc chắn. KD1→ISP2 còn 3/4 dù checklist người dùng đánh dấu hoàn thành; ưu tiên bằng chứng ảnh, không tự nâng thành 4/4. Cần ping lại duy nhất đích này và lưu kết quả để chốt 56/56 nếu đạt. Nếu timeout lặp lại, kiểm tra ARP/routing/PAT trên luồng tương ứng, không sửa hàng loạt.

| Phạm vi | Endpoint | Ca có phản hồi cuối | Ca đủ 4/4 cuối | ICMP cuối |
|---|---:|---:|---:|---:|
| Ba branch (mục 29.7) | 6 | 12/12 | 12/12 | 48/48 |
| HQ | 7 | 14/14 | 13/14 | 55/56 |
| Tổng | 13 | 26/26 | 25/26 | 103/104 (99,0%) |

TTL HQ 252 tới ISP1, 251 tới ISP2 trong ảnh, phù hợp với thêm một hop tới ISP2 qua ISP1; không phải bằng chứng đường truyền dự phòng ISP2. Loopback chỉ mô phỏng đích Internet, không phải Internet thật hoặc kiểm thử HTTP/DNS/throughput. Không cộng các bài ping khác thời điểm thành một bài test duy nhất hoặc suy ra SLA.

### 30.4. PAT runtime cả bốn Edge

| Router | Hits | Misses | Expired translations | ACL permit matches | Active lúc đọc |
|---|---:|---:|---:|---:|---:|
| BR1-E (snapshot trước tích hợp HQ) | 16 | 17 | 17 | 34 | 0 |
| BR2-E (snapshot trước tích hợp HQ) | 16 | 16 | 16 | 32 | 0 |
| BR3-E (snapshot trước tích hợp HQ) | 16 | 16 | 16 | 32 | 0 |
| HQ-E (sau ping HQ) | 78 | 1137 | 79 | 158 | 0 |

HQ-E outside Serial0/3/0 và Serial0/3/1, inside Gi0/0 và Gi0/1. NAT_HQ dòng permit `10.10.0.0 0.0.31.255 any` đạt 158 matches. Cấu hình PAT vẫn dùng Serial0/3/0 (192.0.2.2), không có PAT failover ISP2. Cả bốn Edge có ping thành công + NAT hits + expired translations + ACL matches, đủ bằng chứng chức năng PAT cơ bản hoạt động. Snapshot HQ trước test: 0 hits, 21 misses, 0 expired. Các counter tích lũy không ánh xạ một-một với 56 gói của lượt kiểm tra cuối; không diễn giải 1137 misses là số gói mất. Bảng translation/Dynamic mappings trống khi đọc không phủ định bản ghi đã hết hạn; chưa bắt được inside-local/global đang active hoặc packet capture chứng minh từng địa chỉ cụ thể. Nếu cần minh họa, dùng Simulation Mode lọc ICMP, kiểm tra PDU inbound/outbound trên Edge, hoặc chạy lặp ping và xem bảng ngay. Không thay đổi NAT timeout/cấu hình chỉ để chụp ảnh nếu không cần thiết.

### 30.5. Trạng thái và việc tiếp theo

| Hạng mục | Trạng thái mới nhất |
|---|---|
| Mốc 0–2 | Thiết kế giấy hoàn thành; Word nháp còn cập nhật kết quả |
| 3A–3C | LAN baseline hoàn thành, 67/67 ca cuối; failover chưa kiểm thử |
| D0–D1 | Phần cứng, mapping, 5 DCE, capability, 6/6 WAN peer ping cuối PASS |
| D2 | BGP một ISP hoạt động; Dual-ISP vẫn là giới hạn chưa đạt |
| D3–D4 | 4/4 Edge cấu hình và có bằng chứng runtime PAT; 3 branch Internet 12/12 4/4; HQ 14/14 reachable, 13/14 4/4 |
| HQ integration | 2 link up/up, 2 adjacency mới FULL, 10 VLAN ECMP, OSPF default hai Core đã hoạt động |
| 3E | Chưa triển khai IPsec; cần capability gate và underlay peer route |
| SSL VPN/2FA, VoIP, DHCP/DNS, ACL, QoS | Thiết kế hoặc cấu hình nền; chức năng dịch vụ chưa kiểm thử |
| Mốc 4–5 | Failover, toàn hệ thống, report cuối chưa hoàn thành |

1. Ping lại PC-A-KD1 → 198.18.2.1. Nếu 4/4 thì HQ 56/56 và tổng 104/104 ở lượt cuối; chỉ cập nhật sau bằng chứng. Lưu startup-config của các thiết bị đã thay đổi, Save As `NT113_Moc03D_WAN_Baseline.pkt` (tên đề xuất), tạo bản làm việc `NT113_Moc03E_VPN.pkt`. Chưa xác nhận các file checkpoint đã được lưu; bảo vệ backup cũ, không tự sửa hash lịch sử HQ.
2. Chuyển sang 3E: capability gate trên bản PoC 2911 riêng, xác minh security license và các nhóm lệnh IKEv2/VTI, IKEv1/crypto map hoặc GRE over IPsec. Không thay đổi main topology để thử syntax. Chọn giải pháp sau kết quả thực tế; ưu tiên IPsec site-to-site thật, không thay bằng GRE không mã hóa. Nếu dùng policy-based IPsec thay VTI, cần thiết kế routing/crypto ACL phù hợp, không mặc định OSPF chạy qua policy-based tunnel. Ghi rõ mức đáp ứng và giới hạn của phương án thay thế.
3. Underlay peer reachability: cả 3 branch đang có static /32 Null0 AD254 cho 192.0.2.2 và 198.51.100.2; vì /32 cụ thể hơn default nên hiện có thể chặn ping/tunnel tới HQ. Chuẩn bị route /32 cụ thể đúng next-hop ISP1 từ từng branch (và đường trả về phù hợp tại HQ), bảo toàn Null0 fallback nếu phù hợp. Không xóa lớp chặn private hoặc NAT exemption để làm ping giả thành công; không quảng bá private LAN ra ISP. Xác minh peer ping từ WAN nguồn thích hợp, sau đó VPN SA, encrypt/decrypt counters, ping LAN↔LAN; kiểm tra cả Internet/PAT không bị phá. Chỉ mở rộng từ BR1 mẫu sang BR2/3 sau khi chạy được. Không mặc định 6 tunnel dự phòng đã khả thi.
4. Sau VPN, tiếp tục Voice VLAN/PoE/IP-PBX, DHCP/DNS/ACL/QoS, SSL VPN/2FA capability và failover trên bản sao. Xin giảng viên duyệt phương án thay thế nếu PT không đáp ứng, không tự tuyên bố đạt yêu cầu gốc. Tiến độ 60–65% toàn đồ án không tính slide là ước tính trước khi đóng WAN; không phải điểm số hay số liệu nghiệm thu.

### 30.6. Bàn giao Claude/Codex

**Claude:** Cập nhật slide hiện có, dùng mục 30 ưu tiên mục 29. Đổi sơ đồ WAN sang HQ Edge đã nối cả hai Core. Bổ sung 10 VLAN ECMP, 2 adjacency mới, bằng chứng BGP default → OSPF Type-5 → O*E2 trên Core. Có thể dùng lỗi default LSA và cách khắc phục như một ví dụ kiểm thử, không khẳng định nguyên nhân bug. Tóm tắt 13 endpoint, 26/26 reachability, 25/26 full, 103/104 ICMP cuối có ảnh; 4/4 Edge PAT runtime với bảng counters theo snapshot. Chừa placeholder cập nhật KD1 nếu có log mới. Không nói cả 26 ca đạt 100% hoặc BGP dual ISP/failover đã chạy. Không bịa ảnh translation, tunnel SA, SSL VPN, thoại. Sơ đồ thiết kế và trạng thái thực nghiệm phải phân biệt rõ.

**Codex (khi được giao việc):** Đọc context này và workspace hiện hành; cập nhật model/docs để ghi delta Gi0/2 của C1/C2 và thao tác tái originate đã quan sát; không ghi đè baseline, không chạy toàn validator chỉ vì cập nhật tài liệu. Chuẩn bị Mốc 3E theo từng bước: capability gate cụ thể với lệnh PoC, phương án route /32 peer và kiểm tra underlay, sau đó mới sinh cấu hình VPN BR1 mẫu theo kết quả gate. Không tự lựa chọn IKEv2/VTI hay crypto map khi chưa có xác nhận. Giữ thiết kế hub-and-spoke, địa chỉ và NAT exemption hiện hành; không tự sửa file .pkt/Word, không Git, không GUI automation. Không tuyên bố VPN runtime từ config offline.

**Changelog:** giữ nguyên phần lịch sử 0–29, thay header và thêm mục 30. Nguồn mới: log cấu hình Core và route/OSPF HQ-E/C1/C2 ngày 09/12 (21:37 ICT), log phục hồi default LSA và route hai Core (22:01 ICT), bảy ảnh ping HQ và NAT statistics/ACL (22:14 ICT). Chưa có ảnh retry KD1–ISP2 4/4, active NAT entry, failover hoặc kết quả VPN. Không sửa báo cáo gốc, cấu hình local hoặc topology từ chat.
