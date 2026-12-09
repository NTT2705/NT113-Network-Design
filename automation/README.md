# Khảo sát tự động hóa Packet Tracer — 03/12/2026

**ĐÃ DỪNG theo yêu cầu người dùng:** không tiếp tục sửa native pipe hoặc phát triển/chạy helper GUI. Nội dung bên dưới là hồ sơ lịch sử, không phải bước tiếp theo. Người dùng đã xác nhận PoC router Merge đạt; triển khai bằng [bộ Merge 3C](../configs/branches/3c/merge/README.md) và [bộ Merge 3D](../configs/wan/3d/merge/README.md).

**Phương án ưu tiên:** thử chức năng **Config > GLOBAL > Settings > Running Config > Merge** trên một router BR1-E mới, trong file thử trắng. Sau đó dùng GUI có giám sát để chọn thiết bị, nhập PC IP, chạy show/ping và thu ảnh/output. Chưa triển khai thực tế; chưa chứng minh Merge, UI Automation hoặc script chạy thành công trên Packet Tracer.

## Kết quả khảo sát thật

| Hạng mục | Kết quả |
|---|---|
| Bản cài | Cisco Packet Tracer 8.2.2 64Bit; registry 8.2.2.400; EXE 8.2.2.0400 |
| EXE | `D:\Cisco Packet Tracer 8.2.2\bin\PacketTracer.exe` |
| Tiến trình | Lượt đọc cuối thấy PID 23184 và 23760, cùng EXE trên; `MainWindowTitle` đều trống. Đây là ảnh chụp trạng thái theo thời điểm, không phải PID để hard-code. Lượt đầu không thấy tiến trình. |
| Windows/Python | Windows 11, Python 3.12.10 64-bit; chi tiết trong `environment_survey.json` |
| Python GUI | Không tìm thấy pyautogui, pywinauto, Pillow/PIL, pywin32, comtypes, uiautomation, pynput, psutil **trong Python đang dùng**. Chưa cài gì. |
| Windows UIA | Có `C:\Windows\System32\UIAutomationCore.dll`; điều này không chứng minh CLI/canvas của PT có accessibility tree dùng được. |
| Công cụ có sẵn | `@oai/sky` import thành công; `list_windows()` lỗi native pipe không tồn tại, lặp lại vẫn lỗi. Chưa lấy được cây UIA hoặc screenshot thật. |
| Truy vấn WMI/CIM | `Win32_Process` bị Access denied; đọc tiến trình bằng `Get-Process` thành công. Không yêu cầu quyền admin. |
| Tác động | Không click, gõ, đổi clipboard, khởi chạy app, mở/sửa `.pkt`, sửa Word, cài thư viện hay dùng Git. Không gọi API PT. |

Lỗi computer-use: `Computer Use native pipe is unavailable: failed to connect native pipe: The system cannot find the file specified. (os error 2)`.

Vì vậy **hiện tôi chỉ có thể chuẩn bị/kiểm tra file; chưa thể điều khiển GUI thay bạn trong phiên này**. Cần khôi phục cầu nối computer-use rồi khảo sát lại cửa sổ. Mở Packet Tracer riêng không bảo đảm sửa được cầu nối này. Nếu không khôi phục nhanh, dùng Merge thủ công ngay; chưa cần cài Python GUI.

## Vì sao ưu tiên Merge

Tài liệu **đi kèm đúng bản cài 8.2.2** xác nhận router và switch hỗ trợ export running/startup, load `.txt` vào startup và merge file vào running. Load startup không đồng nghĩa running thay đổi ngay; PoC dùng Merge để tránh reload. Merge có thể giữ lại cấu hình cũ, nên chỉ thử trên router mới; không dùng nó như cơ chế reset hay rollback.

- Nguồn cục bộ: [config_routers.htm](<D:/Cisco Packet Tracer 8.2.2/help/default/config_routers.htm>), [config_switches.htm](<D:/Cisco Packet Tracer 8.2.2/help/default/config_switches.htm>).
- Nguồn trực tuyến chính thức: [Configuring Routers](https://tutorials.ptnetacad.net/help/default/config_routers.htm), [Configuring Switches](https://tutorials.ptnetacad.net/help/default/config_switches.htm). Trang online hiện có cả nội dung 9.0; kết luận cho máy này dựa trên bản Help local.

Không đưa nguyên kịch bản CLI có `configure terminal`/`end` lặp lại vào Merge. Script chuẩn bị trích riêng C1/C2 từ **file 3C gốc**, tạo candidate kiểu running-config: bỏ wrapper EXEC, đổi `exit` thành dấu phân cách `!`, thêm `end` cuối. Các lệnh cấu hình vẫn giữ thứ tự và nội dung. Hai file candidate **chưa được IOS parser của PT kiểm chứng**. Nếu Merge bỏ lệnh hoặc báo lỗi, dừng và dùng hai file `*-CLI.txt`; không thử nhiều lần mù trên cùng thiết bị.

## API/Extensions và dựng topology

PT đã có Script Modules (Qt ECMAScript/JavaScript), IPC/PTMP và Java Framework. Thư mục Help có JAR `pt-cep-java-framework-8.1.0.0.jar` và docs ZIP; API reference ghi **8.1.0**, dù ứng dụng là 8.2.2. Đây không phải REST endpoint để gửi IOS bằng HTTP trực tiếp.

Các khả năng có tài liệu:

| API | Công dụng | Phần chưa kiểm chứng |
|---|---|---|
| `ipc.network().getDevice(name)` | Chọn đối tượng thiết bị theo tên | Quyền module và đối tượng runtime |
| `CiscoDevice.enterCommand(commandStr, modeStr)` | Gửi IOS; mode `user`, `enable`, `global` hoặc mode hiện hành | Cách ánh xạ pair status/output sang JS, pager, lệnh bất đồng bộ/ping |
| `getPort(...).setIpSubnetMask(ip, mask)` | Gán IP/mask cổng | Cách đặt gateway/Static cho PC và readback đầy đủ |
| `LogicalWorkspace.addDevice(...)`, `createLink(...)`, `Device.setName(...)` | Tạo thiết bị, nối cổng, đặt tên | DeviceType/model/module, kiểu cable, trả về ID và kiểm tra link thực tế |

[Script Engine](https://tutorials.ptnetacad.net/help/default/scriptModules_scriptEngine.htm), [Extensions API](https://tutorials.ptnetacad.net/help/default/IpcAPI/index.html), [LogicalWorkspace](https://tutorials.ptnetacad.net/help/default/IpcAPI/class_logical_workspace.html). Help local nằm tại `D:\Cisco Packet Tracer 8.2.2\help\default\`.

Script Module có thể chạy bên trong PT, không nhất thiết phải cài Python/Java hoặc mở server. Tuy nhiên vẫn cần tạo/import module, chọn quyền và kiểm chứng API. IPC ExApp dùng `.pta` và PTMP, mặc định TCP 39000; chưa kiểm tra listener/socket và chưa thay đổi thiết lập IPC. Không bật remote access chỉ để làm PoC local. Chưa thấy một extension có sẵn đã được xác minh đáp ứng triển khai 3C ngay.

**Không chọn tự động kéo thả/nối dây ở bước đầu:** chưa có screenshot, UIA tree hay tọa độ đã xác minh; zoom/canvas/port menu dễ gây nối nhầm. API là hướng tốt hơn nếu cần lặp topology nhiều lần, nhưng chi phí kiểm chứng chưa hợp deadline hiện tại. Trước mắt dựng BR1 thủ công theo [port map 3C](../configs/branches/3c/port_map.md), xác nhận cổng thật rồi mới cân nhắc nhân rộng. Cả ba chi nhánh vẫn dùng cấu hình/mẫu sinh hiện có, không viết lại thiết kế.

## File đã chuẩn bị và kiểm tra

- `../scripts/prepare_automation_poc.py`: chỉ dùng thư viện chuẩn; mặc định dry-run, `--write` sinh tám file PoC, `--check` kiểm tra chúng còn khớp nguồn.
- `poc/manifest.json`: nguồn + SHA-256, hai phase IOS BR1-E, IP BR1-PC10, lệnh kiểm tra, tên/path file thử.
- `poc/BR1-E-C1-MERGE-CANDIDATE.txt`, `poc/BR1-E-C2-MERGE-CANDIDATE.txt`: chỉ dùng thử Merge trên router mới.
- `poc/BR1-E-C1-CLI.txt`, `poc/BR1-E-C2-CLI.txt`: cấu hình CLI dự phòng lấy từ nguồn.
- `poc/BR1-E-POC-SHOW.txt`, `poc/BR1-PC10-POC-SHOW.txt`, `poc/BR1-PC10-IP.txt`: kiểm tra cô lập và IP.
- `supervised_poc.mjs`: helper dùng computer-use sẵn có, **không phải script `node` tự chạy ngoài terminal**. Import không phát input; hiện chưa thể kiểm thử GUI do lỗi bridge.
- `test_guards.mjs`: kiểm tra với GUI giả lập, tuyệt đối không điều khiển Windows.
- `environment_survey.json`, `validation_3cd.txt`, `validation_poc.txt`: kết quả khảo sát/kiểm tra thật, tách khỏi evidence mô phỏng.

Lệnh chạy từ workspace:

```powershell
python -B scripts/prepare_automation_poc.py
python -B scripts/prepare_automation_poc.py --check
node --check automation/supervised_poc.mjs
node automation/test_guards.mjs
python -B scripts/validate_3cd.py --self-test --report automation/validation_3cd.txt
```

Validator 3C/3D: **PASS 2.995 assertions, 0 lỗi; 12 ca cài lỗi được phát hiện; SHA-256 của 26 file HQ/context/.pkt không đổi**. Đây là kiểm tra tĩnh, không phải kết quả IOS, ping, OSPF/BGP/NAT hay failover.

PoC offline: **8/8 file sinh khớp nguồn; JavaScript qua kiểm tra cú pháp; 10/10 ca guard với GUI giả lập đạt** (khóa mặc định, sai/nhập nhằng tài liệu, HQ, gate PC, đổi tên thiết bị, sai focus, nhập một dòng/Enter, dừng khẩn). Không dùng kết quả mock để kết luận GUI thật an toàn hoặc hoạt động. Chưa xác minh một giao diện dòng lệnh headless để import cấu hình vào `.pkt`; không chỉnh cấu trúc binary của `.pkt`.

## Quy trình PoC một thiết bị — chỉ bắt đầu sau khi được phép

1. Bạn lưu công việc đang mở nếu có; chỉ để một instance PT thử nghiệm. Nếu có đăng nhập hoặc hộp thoại quyền, bạn tự xử lý. Tôi chưa đóng/kill hai tiến trình đang thấy.
2. Tạo **document trắng mới**, Save As `D:\NT113_Workspace\automation\test\NT113_AUTOMATION_POC.pkt`. Tạo thư mục `test` nếu chưa có. Không mở HQ để thử, không Save đè bản HQ. File `.pkt` thử hiện **chưa được tạo**.
3. Đặt một router 2911 mới, Display Name `BR1-E`, kiểm tra có `GigabitEthernet0/0`. Chưa cần HWIC-2T/WAN/cable cho phép thử CLI này. Xem cấu hình ban đầu để xác nhận đúng router mới; hostname ban đầu có thể là `Router`, khác Display Name.
4. Mở BR1-E > Config > Settings > Merge file C1. Chuyển CLI, kiểm tra hostname và `show ip interface brief`. Sau đó Merge C2, chạy từng lệnh trong `BR1-E-POC-SHOW.txt`. Nếu hộp thoại/CLI lỗi, dừng chụp lại. Không tự save startup hoặc file test sau lỗi.
5. Tiêu chí một router: hostname BR1-E; G0/0 `10.100.1.1/30`; Loopback0 `10.100.2.11/32`; OSPF process 1/router-id đúng; ping loopback chính nó thành công. G0/0 chưa cắm dây có thể down; **không kỳ vọng OSPF neighbor hoặc ping PC** khi chưa dựng LAN. Đối chiếu `show running-config`, không chỉ dựa vào không thấy thông báo lỗi.
6. Thu ảnh/output thật, ghi thao tác Merge hay CLI, lỗi/thiếu lệnh nếu có. Chỉ đánh dấu router PoC đạt sau đối chiếu. Sau đó mới mở bước thử PC, không tự chuyển sang BR2/BR3 hay 3D.
7. Bước PC sau gate: thêm PC-PT `BR1-PC10`, Desktop > IP Configuration > Static: `10.20.0.10`, mask `255.255.255.0`, gateway `10.20.0.1`, DNS trống. Readback bằng `ipconfig`, ping chính nó. Ping self chỉ xác nhận IP stack, không chứng minh mạng thông. Muốn ping gateway/liên VLAN phải dựng đủ BR1-CC/AS, xác minh dây/cổng và dùng bộ 3C/checks hiện có.

## Helper GUI có giám sát

Khi bridge hoạt động **và bạn đã cho phép input**, tôi dùng `node_repl`:

```javascript
globalThis.sky = (await import('@oai/sky')).sky;
globalThis.poc = await (await import('file:///D:/NT113_Workspace/automation/supervised_poc.mjs')).createPoc(sky);
await poc.arm('USER_APPROVED_TEST_ONLY_AND_PATH_VERIFIED');
```

`arm` không tự chứng minh bạn đã cho phép: người vận hành chỉ gọi sau lời đồng ý thật và đã đối chiếu đường dẫn Save As. Tiêu đề cửa sổ thường chỉ hiện basename; script không thể xác minh path đầy đủ chỉ từ title. Nếu tên cửa sổ không khớp hoặc có nhiều cửa sổ tài liệu, dừng để khảo sát, không nới điều kiện cho qua.

Từ screenshot/cây UIA mới nhất, tôi chọn thiết bị bằng `clickElement(index)` hoặc `clickPoint(x,y)` rồi `selectDevice('BR1-E')`. Dùng một click riêng để chọn tab CLI. Không có tọa độ hard-code; từng input luôn được quan sát lại. Nếu title thiết bị không đúng chính xác `BR1-E`, helper từ chối; cần hiệu chỉnh dựa trên cửa sổ thật trước khi dùng.

Nếu thử CLI thay Merge: `typeLine('C1', 0, focusedElementString)` chỉ nhập **một dòng** từ manifest; sau khi xem lại trạng thái, `pressReturn(focusedElementString)` gửi Enter riêng. Tương tự C2 và `checks`. Kiểm tra prompt trước khi gửi: setup dialog có thể cần `no`, CLI user EXEC cần `enable`; chỉ chọn hai dòng `bootstrap` khi thực sự nhìn thấy prompt tương ứng. Không lặp tự động. Cách này chậm hơn Merge và là fallback bảo đảm kiểm soát, **chưa phải bulk paste tự động**.

Sau khi router đạt thật, `enablePcStage('BR1-E_VERIFIED_SUCCESS_WITH_REAL_OUTPUT')` mở gate cho `BR1-PC10`. Chọn Desktop/IP Configuration/Static từ trạng thái vừa quan sát, rồi `setPcField('ip'|'mask'|'gateway', index)` với đúng ô UIA. Nếu PT không cung cấp ô editable đáng tin cậy, nhập PC thủ công; không đoán chỉ số. Các thao tác Merge/file picker được xử lý theo từng trạng thái quan sát trong phiên, chưa có macro hoàn chỉnh cho chúng.

`capture('BR1-E-after-C2')` lưu raw accessibility text và ảnh nếu API trả về, dưới `automation/evidence/`. Ảnh chỉ chứa phần CLI đang hiện; UIA text có thể thiếu scrollback/pager. Chưa có ảnh/output runtime nào được tạo trong lần khảo sát. Muốn log đầy đủ cần quan sát pager/scroll từng bước hoặc export running-config qua GUI; không coi ảnh một màn hình là toàn bộ log.

**Dừng khẩn:** nhấn Stop của phiên trợ lý hoặc gọi `poc.stop()`; cũng có thể tạo file `automation/STOP` để chặn input kế tiếp. Script không có vòng lặp hay hàng đợi, mỗi action chỉ một click/một dòng/một Enter. STOP không rút lại ký tự đã gửi hoặc hủy input đang diễn ra; sau dừng phải quan sát lại. Mất cửa sổ, đổi title, đổi nguồn/hash, thiếu focus, snapshot quá 30 giây, lỗi API hoặc STOP đều khóa helper; không retry mù. Lệnh show/ping chỉ chạy trong terminal mô phỏng của PT, không phải Windows Terminal/PowerShell/CMD.

## Phân chia công việc và quyền cần thiết

| Công việc | Tôi thực hiện được | Bạn cần làm |
|---|---|---|
| Sinh/kiểm tra cấu hình, chuẩn bị import, đối chiếu IP | Đã làm bằng file hiện có | Xác nhận topology/cổng khi đã dựng |
| Chọn thiết bị, CLI, cấu hình, PC IP, show/ping, ảnh | Có thể thử có giám sát **khi bridge hoạt động và được cho phép** | Đồng ý input trên file thử; không thao tác cạnh tranh trong lúc một bước đang chạy |
| Đăng nhập, quyền bảo mật Script Module | Không tự xử lý | Tự xử lý nếu xuất hiện |
| Dựng/đặt tên/nối dây tất cả branch | Chưa có bằng chứng đủ tin cậy để tự động | Dựng thủ công theo port map trước; có thể nhờ tôi từng bước sau PoC |
| Cài thư viện Python | Chưa cần cho hướng Merge + computer-use | Chỉ cần cấp phép riêng nếu sau này chọn fallback Python |

Quyền đề xuất cho bước kế: cho phép tạo/mở **file thử mới nêu trên**, điều khiển chuột/bàn phím trong PT để thử **BR1-E duy nhất**, chạy show/ping và lưu evidence local. Chưa xin quyền cài thư viện, đổi thiết lập IPC/security hoặc triển khai hàng loạt. PC là gate tiếp theo sau router, không nằm trong đợt nhập liệu đầu.

Theo [computer-use SKILL.md](<C:/Users/I PC/.codex/plugins/cache/openai-bundled/computer-use/26.1013.40934/skills/computer-use/SKILL.md>) và [guidance.md](<C:/Users/I PC/.codex/plugins/cache/openai-bundled/computer-use/26.1013.40934/docs/guidance.md>), giới hạn bắt buộc là “Do not automate user authentication dialogs” và “Do not act on security or privacy permission requests.” Vì vậy bạn tự xử lý đăng nhập/cấp quyền nếu gặp. Việc chưa gửi input hiện tại còn tuân theo chính ràng buộc bạn đặt: **chưa điều khiển chuột/bàn phím khi chưa cho phép**.
