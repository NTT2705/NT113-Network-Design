# 3D — BGP cơ bản / PAT một ISP / chuyển dự phòng thủ công

**Checkpoint mới 09/12/2026:** WAN cơ bản, tích hợp hai Core HQ và PAT bốn Edge đã có kết quả theo context mục 30. Internet 26/26 reachable, 25/26 đủ 4/4, 103/104 echo cuối; KD1→ISP2 còn retry. Xem [trạng thái đối chiếu](../../vpn/3e/CURRENT_STATE.md) và [chuẩn bị E0/E1](../../vpn/3e/README.md). Phần dưới là hướng dẫn triển khai lịch sử; không nhập lại D1–D4 hoặc delta Core khi hệ thống đang chạy.

**Triển khai ngay theo [README Merge](merge/README.md): tên file, thiết bị, thứ tự D1–D4 và lệnh kiểm tra.** Bộ hiện hành đã bỏ prefix-list, route-map, Local Preference và NAT route-map. Không dùng lại bản D2/D3 nâng cao cũ.

D1 giữ nguyên các lệnh IP/HDLC/clock/OSPF/loopback/route underlay. Topology, Cisco 2911, 7 HWIC-2T, Serial slots, Ethernet, IP và ASN không đổi. Người dùng xác nhận WAN đã nối, 5 Serial ISP là DCE V.35; chưa có kết quả mới cho serial up/up, BGP Established hoặc PAT runtime.

D2 mỗi ISP chỉ originate 0.0.0.0/0 bằng network 0.0.0.0 mask 0.0.0.0; static default Null0 AD254 tại ISP là nguồn prefix lab. Các route public cụ thể của D1 vẫn thắng /0. Đây không phải Internet thật.

HQ không có network/redistribute trong BGP và **chỉ cấu hình một neighbor tại một thời điểm**, mặc định ISP1. ISP2 có neighbor HQ chờ nhưng không Established. Không có phiên BGP ISP1–ISP2. Không dùng bộ lọc chưa xác minh. Việc không originate LAN không tự ngăn transit nếu HQ bật hai peer: vì vậy tuyệt đối không bật hai neighbor cùng lúc trong profile này. AS-loop prevention không thay chính sách chống transit đầy đủ.

D3 HQ dùng ACL NAT_HQ + interface overload duy nhất qua ISP1; branch dùng WAN Serial0/3/0. D4 vẫn default OSPF có điều kiện RIB ở HQ, default cục bộ CC branch. Các delta LAN chỉ được chuẩn bị riêng, không áp vào HQ/branch đang chạy bằng script.

**Giới hạn:** chọn ISP và đổi PAT đều thủ công, có gián đoạn; không đạt Local Preference 200/100, hai phiên BGP đồng thời có policy, auto BGP failover, auto NAT failover hoặc upstream tracking. Giữ các yêu cầu này là chưa đáp ứng trong PT, không báo nghiệm thu đầy đủ. Không mở rộng công nghệ trong lần cập nhật này.

Xem [port map](port_map.md), [capability gate](CAPABILITY_GATE.md), [checklist](CHECKLIST.md), [VPN readiness](VPN_READINESS.md).

Sinh lại từ workspace:

    python -B scripts/generate_3cd.py --stage 3d --format cli --overwrite
    python -B scripts/generate_3cd.py --stage 3d --format merge --overwrite
    python -B scripts/validate_3cd.py --self-test --report evidence/validate_3d_basic_bgp.txt

Validator kiểm tra D1 bất biến, một neighbor/một PAT, không redistribute/LAN export, route peer /32 và underlay giả định; không thực thi PT. Hash HQ lịch sử không được cập nhật: đọc riêng CONFIG_RESULT và PRESERVATION.
