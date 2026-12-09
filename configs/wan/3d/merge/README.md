# Import nhanh 3D — BGP cơ bản, PAT một ISP

Đường dẫn dưới đây tính từ **configs/wan/3d/merge/**. Chọn đúng thiết bị > Config > GLOBAL > Settings > **Running Config > Merge**; kiểm tra sau từng phase. Không dùng bản D2/D3 nâng cao cũ.

D1 đã đúng thì không nhập lại. Các lệnh D1 giữ nguyên. BGP remote-as và câu lệnh PAT interface overload với ACL số/GigabitEthernet đã được CLI chấp nhận. D3 hiện hành đã phù hợp phương án này, không sinh lại. Biến thể ACL tên/Serial, default origination, Established, translation từ PC và chuyển neighbor vẫn cần kiểm tra thực tế.

## Tên file và thứ tự chính xác

| Pha | Thiết bị | File Merge |
|---|---|---|
| D1.1 | ISP1 | [module_gated/ISP1-D1.txt](module_gated/ISP1-D1.txt) |
| D1.2 | ISP2 | [module_gated/ISP2-D1.txt](module_gated/ISP2-D1.txt) |
| D1.3 | HQ-E | [module_gated/HQ-E-D1.txt](module_gated/HQ-E-D1.txt) |
| D1.4 | BR1-E | [module_gated/BR1-E-WAN-D1.txt](module_gated/BR1-E-WAN-D1.txt) |
| D1.5 | BR2-E | [module_gated/BR2-E-WAN-D1.txt](module_gated/BR2-E-WAN-D1.txt) |
| D1.6 | BR3-E | [module_gated/BR3-E-WAN-D1.txt](module_gated/BR3-E-WAN-D1.txt) |
| D2.1 | ISP1 | [capability_gated/ISP1-D2.txt](capability_gated/ISP1-D2.txt) |
| D2.2 | ISP2 | [capability_gated/ISP2-D2.txt](capability_gated/ISP2-D2.txt) |
| D2.3 | HQ-E | [capability_gated/HQ-E-D2.txt](capability_gated/HQ-E-D2.txt) |
| D3.1 | HQ-E | [capability_gated/HQ-E-D3.txt](capability_gated/HQ-E-D3.txt) |
| D3.2 | BR1-E | [capability_gated/BR1-E-WAN-D3.txt](capability_gated/BR1-E-WAN-D3.txt) |
| D3.3 | BR2-E | [capability_gated/BR2-E-WAN-D3.txt](capability_gated/BR2-E-WAN-D3.txt) |
| D3.4 | BR3-E | [capability_gated/BR3-E-WAN-D3.txt](capability_gated/BR3-E-WAN-D3.txt) |
| D4.1 | BR1-CC | [routing_gated/BR1-CC-DEFAULT-D4.txt](routing_gated/BR1-CC-DEFAULT-D4.txt) |
| D4.2 | BR2-CC | [routing_gated/BR2-CC-DEFAULT-D4.txt](routing_gated/BR2-CC-DEFAULT-D4.txt) |
| D4.3 | BR3-CC | [routing_gated/BR3-CC-DEFAULT-D4.txt](routing_gated/BR3-CC-DEFAULT-D4.txt) |
| D4.4 | HQ-E | [routing_gated/HQ-E-D4.txt](routing_gated/HQ-E-D4.txt) |

**Delta HQ cách ly:** hq_future_additions/HQ-C1-ADDONLY-D1.txt → HQ-C1 và HQ-C2-ADDONLY-D1.txt → HQ-C2. Không áp vào HQ đang hoạt động trong nhiệm vụ này. Chỉ dùng trong lượt tích hợp riêng trên bản sao được phép, sau xác minh Gi0/2, backup và hai link Core. D4 HQ chỉ đến được LAN khi OSPF/Core đã sẵn sàng. Branch WAN yêu cầu LAN 3C có trước; không nhập lại C1/C2.

## Kiểm tra D1

Chạy show ip interface brief, show ip route, show controllers serial ... và ping peer theo [checks/*-SHOW.txt](../checks/). Serial phải up/up; clock phía ISP DCE V.35. [Port map đầy đủ](port_map.md).

HQ S0/3/0 → ISP1 S0/2/0; HQ S0/3/1 → ISP2 S0/3/0. BR1/2/3 S0/3/0 → ISP1 S0/2/1, S0/3/0, S0/3/1. Branch S0/3/1 để trống. Ping trực tiếp từng /30 và ISP1↔ISP2 trước D2. HQ chưa có default ở D1 nên chưa kỳ vọng ping public xa hoặc trả về branch.

## Kiểm tra D2

    show running-config
    show ip bgp summary
    show ip bgp
    show ip route

HQ chỉ cấu hình **neighbor 192.0.2.1 AS65001**, Established, nhận đúng một prefix /0; route BGP default qua ISP1. Neighbor ISP2 đã được gỡ, không chỉ trạng thái down. ISP2 có thể Idle/Active chờ HQ, đây là trạng thái dự kiến.

ISP chỉ có network 0.0.0.0 mask 0.0.0.0 và static Null0 /0 AD254 để originate default lab. Không quảng bá LAN/private hay redistribute tại HQ/ISP; không có peer BGP ISP1↔ISP2. **Không có bộ lọc BGP:** nếu thấy prefix khác /0, dừng rà soát cấu hình cũ. Không bật neighbor thứ hai tại HQ để tránh tái quảng bá tuyến giữa ISP.

Branch ping 192.0.2.2 và 198.51.100.2 bằng source WAN; HQ ping trả 203.0.113.2/.6/.10 bằng source public, và ping 198.18.1.1/198.18.2.1. Nếu cần dùng extended ping: tại # nhập ping, chọn target, Extended commands y và source WAN IP.

Nếu network 0.0.0.0 mask 0.0.0.0 hoặc no neighbor ... remote-as ... lỗi, dừng D2. Dạng lệnh có trong Help local nhưng chưa có bằng chứng runtime. Không thay bằng static default HQ rồi báo BGP đạt.

## Kiểm tra D3 và D4

HQ D3 chỉ overload NAT_HQ qua Serial0/3/0, giữ RFC1918 exemptions. Hai cổng ip nat outside không có nghĩa overload tự chọn được cả hai ISP. File compatibility/HQ-E-PAT-ISP1-ONLY-D3COMPAT.txt là cách nhập thay thế cùng policy; chọn một trong hai, không nhập cả hai và không dùng khi đang chọn ISP2.

Sau D3: show running-config, show access-lists, show ip nat statistics. Người dùng đã thử thành công cú pháp ip nat inside source list 1 interface GigabitEthernet0/0 overload; D3 giữ ACL tên và cổng Serial đúng topology. Kiểm tra biến thể cụ thể khi import; cú pháp được chấp nhận chưa chứng minh translation hoặc PC ping. Nếu lỗi thì dừng.

D4 chỉ sau D2/default/public probes và D3 syntax/roles đạt. Sau D4 chạy:

    show ip route
    show ip protocols
    show ip nat translations
    show ip nat statistics

PC đại diện branch (và HQ sau tích hợp riêng) ping 198.18.1.1/198.18.2.1; phải có translation cho IP PC. HQ outside 192.0.2.2; branch outside 203.0.113.2/.6/.10. Router tự ping không thay bằng chứng PAT. D4 không dùng always; mất /0 trong RIB phải rút OSPF default HQ. Chưa chứng minh upstream tracking khi BGP còn up.

## Chuyển ISP2 thủ công — chỉ sau baseline đạt

1. Dừng luồng PC test. Trên **HQ-E**, Merge [manual_failover/HQ-E-SELECT-ISP2-D2SWITCH.txt](manual_failover/HQ-E-SELECT-ISP2-D2SWITCH.txt): gỡ peer ISP1 trước rồi thêm ISP2. Kiểm tra running-config chỉ một peer, ISP2 Established, default qua 198.51.100.1 và public probes đạt. Nếu dòng no neighbor lỗi, dừng; không để dòng thêm peer thứ hai trở thành cấu hình hoạt động. Merge không rollback nguyên tử, phải kiểm tra cả hai dòng.
2. **Đổi route chưa đổi PAT.** Xem show ip nat translations; nếu còn phiên, dừng traffic và dùng clear ip nat translation * tại dấu # trong lab (cần kiểm chứng hỗ trợ; làm mất các phiên NAT). Nếu không clear/gỡ được vì đang dùng, chờ timeout hoặc xử lý trên lab; không nhập chồng hai overload.
3. Merge [manual_failover/HQ-E-PAT-ISP2-D3SWITCH.txt](manual_failover/HQ-E-PAT-ISP2-D3SWITCH.txt); xác nhận chỉ một overload NAT_HQ qua Serial0/3/1. Nếu lệnh gỡ cũ lỗi nhưng thêm mới chạy, dừng và dùng CLI khôi phục đúng một policy.
4. PC phát luồng mới: outside phải 198.51.100.2. Phiên cũ không được kỳ vọng tồn tại.
5. Phục hồi link ISP1 rồi Merge [HQ-E-SELECT-ISP1-D2SWITCH.txt](manual_failover/HQ-E-SELECT-ISP1-D2SWITCH.txt), kiểm tra route; dừng/clear flow rồi Merge [HQ-E-PAT-ISP1-D3SWITCH.txt](manual_failover/HQ-E-PAT-ISP1-D3SWITCH.txt). Kiểm tra route/PAT trở lại ISP1.

Chỉ shutdown HQ S0/3/0 mà chưa chọn ISP2 thủ công thì **không có auto BGP failover**. Không báo auto NAT failover hoặc Local Preference đạt. Không tắt ISP1 vì cả ba branch dùng ISP1. Sau checkpoint đạt mới lưu startup/file lab riêng, không lưu trạng thái lỗi. Lưu log thật vào evidence/3d/.

[Capability gate](../CAPABILITY_GATE.md), [checklist](../CHECKLIST.md), [VPN readiness](../VPN_READINESS.md), [index file](index.json).
