# Lệnh tách riêng — chưa xác nhận hỗ trợ trên Packet Tracer

Không paste toàn bộ tài liệu. Các khối dưới đây không nằm trong tám file cơ sở và chưa được chạy trên PT. Dùng `?` tại đúng CLI mode để kiểm tra, ghi output. Thiếu hỗ trợ thì giữ cấu hình cơ sở phù hợp và ghi rõ giới hạn; không mặc định các tính năng này đã hoạt động.

## P5B — reference bandwidth 100000 Mbps theo thiết kế

Kiểm tra trên **tất cả 6 L3 switch** trước khi áp:

```text
configure terminal
router ospf 1
 auto-cost reference-bandwidth ?
end
```

Nếu cả sáu hỗ trợ giá trị 100000, paste khối sau riêng trên C1, C2, DA1, DA2, DB1, DB2; sau đó kiểm tra toàn mạng:

```text
configure terminal
router ospf 1
 auto-cost reference-bandwidth 100000
end
```

Đơn vị là Mbps: 100000 = 100 Gb/s. Dùng `show ip ospf`, `show ip ospf interface FastEthernet0/1`, `show ip route` và ping để xác nhận giá trị/cost thực tế và khả năng liên lạc. Không tự đặt bandwidth interface thành tốc độ 10/25 Gb/s vì các link lab thực tế là FastEthernet.

Nếu một switch từ chối, dừng P5B và ghi log; không để mạng hoàn tất với reference bandwidth lẫn lộn. Nếu đã áp trên vài switch, trả các switch đó về giá trị cũ đã ghi trước thử (IOS thường là 100 Mbps; phải xác minh bằng `show ip ospf`), rồi kiểm tra lại. Ví dụ chỉ khi giá trị trước thử là 100: trong `router ospf 1` dùng `auto-cost reference-bandwidth 100`. Bản cơ sở không ghi lệnh này, nên dùng mặc định của simulator. Thiết kế 100000 vẫn là mục tiêu; kết quả baseline với giá trị khác không chứng minh đã đáp ứng tham số đó.

## Passive-interface default — lựa chọn thay cho danh sách tường minh

Bản cơ sở đã passive từng SVI và Loopback0 trước network statements. Không cần đổi để chạy baseline. Nếu `passive-interface default` được hỗ trợ và muốn dùng theo thiết kế, thêm trong process 1 rồi bỏ passive **đúng routed port**:

| Switch | Các cổng cần `no passive-interface` |
|---|---|
| HQ-C1, HQ-C2 | FastEthernet0/1, 0/2, 0/3, 0/4, 0/5 |
| HQ-DA1, HQ-DA2, HQ-DB1, HQ-DB2 | FastEthernet0/1, 0/2 |

Ví dụ cho **một Distribution**, không dùng nguyên khối này cho Core:

```text
configure terminal
router ospf 1
 passive-interface default
 no passive-interface FastEthernet0/1
 no passive-interface FastEthernet0/2
end
```

Trên Core phải thêm ba dòng cho Fa0/3–5. Giữ các dòng passive SVI/Loopback đã có. Khi chuyển, adjacency có thể tạm gián đoạn; kiểm tra lại số neighbor. Nếu default không hỗ trợ, giữ cách explicit trong bản cơ sở. Network statements chọn interface tham gia OSPF, **không tự làm SVI passive**.

## Preempt delay — đề xuất 30 giây, chưa phải giá trị đã chốt

Trong interface SVI, thử `standby <group> preempt delay ?`. Nếu hỗ trợ, ví dụ **Vlan10 trên DA1 và DA2**:

```text
configure terminal
interface Vlan10
 standby 10 preempt delay minimum 30
end
```

Lặp theo VLAN/group phù hợp nếu quyết định áp dụng nhất quán. 30 giây là lựa chọn triển khai đề xuất, không lấy từ quy hoạch IP. Ghi rõ khi dùng. Kiểm tra `show standby`; thử phục hồi Active sau failover. Nếu không hỗ trợ, giữ `standby <group> preempt` cơ bản, không tuyên bố có delay.

## Tracking cả hai uplink — chỉ mẫu để kiểm tra hỗ trợ, không thuộc baseline

Yêu cầu: ưu tiên HSRP **không giảm** khi chỉ một trong Fa0/1–2 mất và còn đường Core khác. Mẫu dự kiến dùng trạng thái `uplink1 OR uplink2`: track tổng chỉ down khi cả hai down, theo [Cisco Enhanced Object Tracking](https://www.cisco.com/c/en/us/td/docs/switches/blades/3040/software/release/12-2_44_se/configuration/guide/swhsrp.html). Không thay bằng hai track độc lập cùng decrement, hoặc logic AND khiến một lỗi đơn làm giảm priority.

Các ID 1/2/10 dưới đây là đề xuất mới và chỉ dùng sau khi xác minh chưa bị chiếm. Thử `track ?`, `track 10 list ?`, và `standby 10 track ?` trên đúng simulator. Ví dụ object cho **một Distribution** nếu enhanced object tracking và boolean OR đều hỗ trợ:

```text
configure terminal
track 1 interface FastEthernet0/1 line-protocol
 exit
track 2 interface FastEthernet0/2 line-protocol
 exit
track 10 list boolean or
 object 1
 object 2
 exit
end
```

Sau đó mẫu gắn vào **Vlan10 trên DA1/DA2** (thay VLAN/group khi áp ở SVI khác):

```text
configure terminal
interface Vlan10
 standby 10 track 10 decrement 20
end
```

Nếu triển khai, áp object và gắn track cho cả 5 SVI trên từng Distribution, nhất quán hai peer. Priority Active 110 giảm 20 thành 90 khi cả hai uplink của nó down, thấp hơn peer khỏe 100; preempt cho phép peer tiếp quản. Không dùng decrement 10 tạo hòa priority. Đây là link-state tracking, không kiểm tra lỗi upstream khi cổng vẫn up; chưa thêm IP SLA ở mốc này.

Tiêu chí thử riêng: một uplink down → track OR vẫn up và priority giữ nguyên; cả hai down → track OR down/priority giảm; peer khỏe tiếp quản và ping liên khu phục hồi; bật lại cả hai link → track up, OSPF hồi phục, HSRP preempt theo cấu hình. Thu `show track`, `show standby`, `show ip ospf neighbor` và ping. Không lưu trạng thái đang shutdown.

Nếu parser không có boolean list/object tracking, dừng phần này, ghi “chưa hỗ trợ/chưa kiểm thử”; giữ baseline không tracking. Không âm thầm dùng tracking một uplink. Mẫu là ý tưởng IOS cần kiểm tra khả năng nền tảng, không phải chứng nhận tính năng của 3560 mô phỏng.

## PortFast/BPDU Guard — chỉ sau xác minh endpoint

Sau khi biết chắc cổng chỉ gắn một PC/Server, kiểm tra CLI trong interface đó. Mẫu có placeholder, **không paste nguyên trạng**:

```text
configure terminal
interface <CONFIRMED_ENDPOINT_INTERFACE>
 spanning-tree portfast
 spanning-tree bpduguard enable
end
```

Nếu một lệnh bị từ chối, ghi rõ từng tính năng được/chưa hỗ trợ. Cổng access cơ sở vẫn cần mode/VLAN đúng. Không áp trên Fa0/1–2 của AA1/AB1, trunk ngang hay routed uplink; không bật PortFast/BPDU Guard toàn cục. Không có cấu hình voice VLAN trong mẫu này.

## Các lỗi cơ sở cần dừng và xem log

| Tình huống | Xử lý tối thiểu |
|---|---|
| 3560 từ chối mode trunk do encapsulation Auto | Kiểm tra `switchport trunk encapsulation ?`; chọn dot1q trước `switchport mode trunk` nếu hỗ trợ. |
| 2960 không có encapsulation command | File Access đã không chứa lệnh đó; kiểm tra có paste nhầm file Distribution không. |
| `spanning-tree mode rapid-pvst` bị từ chối | Giữ trunk shutdown, ghi output và `spanning-tree mode ?`. Có thể đề xuất `spanning-tree mode pvst` để thử cơ sở sau khi thống nhất; PVST+ không tương đương Rapid PVST+, phải ghi thay đổi và đo lại hội tụ. |
| `no switchport`, HSRP, `router ospf 1` bị từ chối | Kiểm tra đúng switch/model/mode, thu `show version` và lỗi; không tự đổi kiến trúc/model hay dựng gateway thay thế. |
| SVI down | Kiểm tra VLAN tồn tại, trunk allowed và STP forwarding; chưa cần thay IP. |
| Sai router ID do OSPF đã tồn tại | Thu running-config/router ID thật; không tự chạy `clear ip ospf process` trong bản paste cơ sở. Việc reset process phải tính đến gián đoạn. |

Tham khảo cú pháp IOS thật: [Cisco Catalyst 3560 HSRP](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst3560/software/release/15-0_1_se/configuration/guide/scg3560/swhsrp.pdf), [Cisco IP Unicast Routing](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst3560/software/release/15-0_1_se/configuration/guide/scg3560/swiprout.html). Các tài liệu này không xác nhận hỗ trợ trong PT; cần output trên máy người dùng.
