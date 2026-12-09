# NT113 Mốc 3C — ba chi nhánh, một mẫu cấu hình

**Bản chuẩn bị offline. Chưa có topology/cổng chi nhánh được xác nhận, chưa chạy IOS hay ping.** HQ đang hoạt động được giữ nguyên. Context hiện hành là [P6, mục 27](../../../context/NT113_Moc_03B_Context_P6.md): HQ đạt 49/49 ca ICMP cuối, failover chưa thử. Các file trong `configs/hq/` không được sinh lại hoặc chỉnh sửa.

## Bắt đầu nhanh

1. Giữ bản HQ baseline và lưu startup-config của HQ ở trạng thái bình thường. Làm việc trên bản sao `.pkt` mới do bạn tự Save As. File baseline có trong workspace không tự chứng minh startup-config đã lưu/mở lại được.
2. Dựng cả ba branch theo [bảng nối dây đề xuất](port_map.md), hoặc dựng BR1 trước rồi lặp model/cổng cho BR2/BR3. Mỗi branch gồm **1 Edge 2911, 1 L3 3560-24PS, 1 Access 2960-24TT, 2 PC**. Tổng 15 thiết bị mới; không nối chi nhánh trực tiếp vào HQ trong 3C.
3. Kiểm tra model/port bằng `show version`, `show ip interface brief`, `show cdp neighbors` và nhãn dây PC. Chỉ paste cấu hình có cổng cố định **sau khi mapping thực tế khớp**. Nếu khác, sửa cổng trong [3cd_plan.json](../../../planning/3cd_plan.json), sinh lại rồi chạy validator. Không suy đoán tên interface theo vị trí kéo dây.
4. Dùng bảng dưới: chạy **C1 trên Edge → CC → AS của cùng branch**, kiểm tra link/trunk; rồi **C2 trên Edge → CC**. C2 chỉ gồm SVI, loopback, OSPF, không cần WAN. Lặp lại cho BR2/BR3. Không paste lại cấu hình HQ.
5. Nhập sáu IP tĩnh theo [endpoint_ip.md](endpoint_ip.md); chạy file kiểm tra và checklist. Sau khi đạt, lưu startup-config trên 9 thiết bị mạng mới, Save As `NT113_Moc03C_Branches_Baseline.pkt`. Không tự đánh dấu đạt trước khi có output thật.

| Branch | Edge | Collapsed Core | Access |
|---|---|---|---|
| BR1 | [BR1-E.txt](proposed/BR1-E.txt) | [BR1-CC.txt](proposed/BR1-CC.txt) | [BR1-AS.txt](proposed/BR1-AS.txt) |
| BR2 | [BR2-E.txt](proposed/BR2-E.txt) | [BR2-CC.txt](proposed/BR2-CC.txt) | [BR2-AS.txt](proposed/BR2-AS.txt) |
| BR3 | [BR3-E.txt](proposed/BR3-E.txt) | [BR3-CC.txt](proposed/BR3-CC.txt) | [BR3-AS.txt](proposed/BR3-AS.txt) |

Vào CLI console, từ `>` nhập `enable`; ở `#` paste block `configure terminal` → `end`, không kèm dấu prompt. Dòng `!` là comment. Nếu có lỗi syntax, dừng block, ghi nguyên lỗi và `show version`; không tiếp tục paste mù. Chưa lưu cấu hình khi pha còn lỗi.

## Mô hình đại diện và lựa chọn mới

```mermaid
flowchart LR
  ISP[ISP1 — bổ sung ở 3D] -. Serial WAN .-> E[BRx-E: Edge 2911]
  E ---|L3 /30| CC[BRx-CC: Collapsed Core 3560]
  CC ---|Trunk 10,20,60,80| AS[BRx-AS: Access 2960]
  AS --- P10[PC VLAN10]
  AS --- P20[PC VLAN20]
  AS -. Cổng chừa, chưa cấu hình .-> PHONE[IP Phone bổ sung ở 3F]
```

Đây là sơ đồ thiết kế, không phải ảnh mô phỏng. Mỗi branch chỉ có một Collapsed Core, nơi đặt SVI, định tuyến liên VLAN, root STP và OSPF; không thêm Distribution riêng hoặc HSRP. [devices_ip.md](devices_ip.md) ghi đầy đủ subnet, mask, gateway và loopback. Gateway VLAN80 là `.1.129/26`, không phải `.1.1`.

Các lựa chọn triển khai mới: tên BR1/2/3-E/CC/AS; cổng trong bảng; PC VLAN10 dùng `10.x.0.10/24`, PC VLAN20 dùng `10.x.1.10/25`; đầu Edge dùng host +1 và CC host +2 của /30; x=20/30/40. Các lựa chọn này không đổi subnet/VLAN/loopback của thiết kế.

Edge G0/0 ↔ CC Gi0/1 là routed link; CC Fa0/1 ↔ AS Fa0/1 là trunk; AS Fa0/2/3 dành cho hai PC. Dùng Auto/cáp đồng phù hợp; hai cổng trunk cần cùng allowed list và native VLAN1. Không sử dụng EtherChannel cho mô hình một uplink.

Chừa AS Fa0/4 cho IP Phone; script không cấu hình hoặc shutdown cổng đó. VLAN60 đã tạo nhưng chưa có `switchport voice vlan`, DHCP/option150, CME/IP-PBX hoặc QoS. 2960-24TT không cấp PoE; khi thêm điện thoại cần adapter nguồn hoặc Access PoE phù hợp. Cổng điện thoại có thể nối PC qua cổng PC của phone sau này; phải cập nhật mapping khi thực hiện. Mô hình này không chứng minh 48-port PoE+ hoặc thông lượng thực tế.

## Điểm dừng kiểm tra

| Sau pha | Kiểm tra | Điều kiện tiếp tục |
|---|---|---|
| Nối dây | CDP cho Edge–CC, CC–AS; nhãn hai PC | Đúng 4 link/branch, không trùng cổng, không dùng cổng phone |
| C1 | `show ip interface brief`, `show vlan brief`, `show interfaces trunk` | /30 up/up, trunk mang 10/20/60/80, PC đúng VLAN |
| C2 | `show ip ospf neighbor`, `show ip route` | Mỗi Edge và CC đúng 1 neighbor FULL; Edge học 4 subnet VLAN, CC học loopback Edge |
| C3 | [CHECKLIST.md](CHECKLIST.md) | Gateway, liên VLAN, tới Edge và chiều về đạt sau ổn định |

`checks/BRx-E-SHOW.txt`, `BRx-CC-SHOW.txt`, `BRx-AS-SHOW.txt` chứa lệnh show để paste ở `#`; file `BRx-PC10-PING.txt` và `BRx-PC20-PING.txt` dùng trong Desktop > Command Prompt của PC. Nếu PT chỉ nhận một dòng, paste lần lượt ba lệnh ping. Show chưa hỗ trợ thì ghi lỗi, không đổi cấu hình chỉ để làm đẹp output.

SVI người dùng/voice/management đều passive OSPF; chỉ Edge–CC hình thành adjacency trong Area0, process1. Không đặt IP quản trị trên Access. Chưa có default route trong 3C; ping HQ/Internet thất bại ở mốc này là ngoài phạm vi, không cần mở WAN để thử LAN cục bộ.

Reference bandwidth giữ mặc định trên thiết bị mới; phải ghi giá trị `show ip ospf`, không tuyên bố 100000 Mbps đã áp dụng. HQ cũng chưa xác nhận P5B. Trước tích hợp 3D, đối chiếu giá trị các router; nếu lệch thì chỉnh **thiết bị mới** về giá trị HQ đang dùng đã quan sát, không tự sửa HQ. Mục tiêu thiết kế 100000 Mbps vẫn được ghi là chưa xác minh nếu chưa dùng đồng nhất. PortFast/BPDU Guard chỉ cân nhắc trên Fa0/2–3 sau kiểm tra CLI; không bắt buộc thêm vào bản paste cơ sở.

## Sinh lại mà không nhập địa chỉ thủ công

Tại `D:\NT113_Workspace`:

```powershell
python -B scripts/generate_3cd.py --stage 3c --overwrite
python -B scripts/validate_3cd.py --self-test
```

Ba script mới `network_model_3cd.py`, `generate_3cd.py`, `validate_3cd.py` mở rộng công cụ hiện có, giữ riêng workflow HQ. Model đọc quy hoạch từ context P6; plan JSON lưu địa chỉ và cổng đề xuất. Không chạy lại `network_model_3cd.py` để ghi đè mapping đã xác nhận. Muốn đổi tên cổng, sửa `ap`/`bp` ở link tương ứng; chỉ đặt `confirmed: true` sau khi có bằng chứng. `--require-confirmed --stage 3c` từ chối sinh khi còn link 3C chưa xác nhận; cờ này không thay thế kiểm tra khả năng IOS.

Generator chỉ ghi trong `configs/branches/3c/` và `configs/wan/3d/`, không vào `configs/hq/`, `.pkt` hoặc Word. Validator kiểm tra IP/subnet/cổng/cấu hình, không tự chạy IOS. Báo cáo thực tế ở [validate_3cd.txt](../../../evidence/validate_3cd.txt).

Khi muốn copy nhanh ba branch, chỉ sao chép **phần cứng chưa cấu hình** hoặc dùng file riêng đúng branch; không nhân bản thiết bị đã có IP/router ID rồi nối mạng với IP trùng.
