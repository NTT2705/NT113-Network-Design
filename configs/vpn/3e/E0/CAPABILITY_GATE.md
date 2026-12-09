# E0 — Capability Gate Cisco 2911 / Packet Tracer 8.2.2

**Chỉ chạy trên file PoC riêng, router 2911 thử nghiệm.** Chưa chạy các lệnh này trên thiết bị thật trong topology đồ án. Không đặt PSK thật, không gắn crypto map vào WAN, không tạo route LAN hoặc phiên VPN ở E0.

## 1. Nhận diện và license

Tại `Router>`:

```ios
enable
show version
show license
show license feature
show running-config
```

Một số lệnh `show license` có thể không được PT mô phỏng. Lưu lỗi và phần Technology Package trong `show version`; không suy ra không có IPsec chỉ từ một lệnh show bị từ chối.

Tại `Router#`, vào config và gõ từng dòng help:

```ios
configure terminal
license boot module c2900 technology-package ?
crypto ?
```

**Cách dùng `?`:** gõ một dòng, chụp/copy output, xóa dòng đang nhập bằng Ctrl+U (hoặc Backspace) trước dòng tiếp theo. Không paste nguyên khối help vì IOS có thể giữ phần lệnh cũ trên dòng. Dấu prompt trong tài liệu chỉ chỉ mode, không nhập vào CLI.

Nếu securityk9 chưa active, help có đúng keyword và crypto cần license: chỉ trên PoC, thử lệnh sau. Đọc và xử lý prompt EULA trực tiếp nếu xuất hiện; không paste câu trả lời hoặc lệnh reload nối liền:

```ios
license boot module c2900 technology-package securityk9
end
copy running-config startup-config
```

Sau khi copy hoàn tất, riêng PoC mới thực hiện:

```ios
reload
```

Sau boot: `enable`, `show version`, `show license` nếu hỗ trợ, rồi thử lại `crypto ?`. Nếu license đã active thì bỏ qua activation/reload. Nếu lệnh bị từ chối, lưu lỗi và tiếp tục kiểm tra các lệnh crypto thực sự có; không cài image, không mua license hoặc thay quyền Windows. Cơ chế activation/reload tham khảo [Cisco Software Activation on ISR](https://www.cisco.com/c/en/us/td/docs/routers/access/sw_activation/SA_on_ISR.html); support PT phải xác nhận riêng.

## 2. IKEv2 và VTI — thử nhanh, không cố sửa cú pháp không có

Ở global config `(config)#`, thử từng dòng help, xóa dòng sau mỗi lần:

```ios
crypto ikev2 ?
crypto ikev2 proposal ?
crypto ikev2 policy ?
crypto ikev2 keyring ?
crypto ikev2 profile ?
crypto ipsec profile ?
```

Nếu `crypto ikev2` đã bị từ chối sau kiểm tra license thì ghi **IKEv2 CLI unavailable trên PoC này**, bỏ các dòng con tương ứng. VTI và IKEv2 là hai capability riêng; IKEv2 thiếu không tự chứng minh VTI cũng thiếu.

Trên PoC dùng Tunnel901 mới, không trùng interface sẵn có:

```ios
interface Tunnel901
shutdown
```

Chỉ khi prompt đã là `(config-if)#`, thử từng dòng:

```ios
tunnel mode ?
tunnel mode ipsec ?
tunnel protection ?
tunnel protection ipsec profile ?
```

Nếu help liệt kê `ipsec ipv4`, thử lệnh đầy đủ `tunnel mode ipsec ipv4` trên tunnel shutdown này. Không thêm source/destination/IP. Nếu `crypto ipsec profile ?` được hỗ trợ, có thể tạo `crypto ipsec profile E0ONLY` tại global config, rồi thử `set transform-set ?`, `set ikev2-profile ?` ở đúng submode. `end` để thoát về EXEC trước khi đổi nhóm thử.

E0 chỉ xác nhận parser/mode. VTI usable còn cần profile binding và dữ liệu mã hóa trong E2. Nếu chỉ có VTI/IKEv1, ghi riêng kết quả để xem xét; không tự đổi thiết kế.

## 3. IKEv1 / crypto map — ứng viên cần thử trước khi sinh E2

Ở global config:

```ios
crypto isakmp ?
crypto isakmp key ?
crypto ipsec transform-set ?
crypto map ?
```

Nếu có `isakmp policy`, tạo policy tạm **chỉ PoC**:

```ios
crypto isakmp policy 901
```

Tại `(config-isakmp)#`, dùng help từng dòng:

```ios
encryption ?
encryption aes ?
hash ?
authentication ?
group ?
lifetime ?
```

Nếu help có AES 256 và pre-share, thử ba dòng đầy đủ để kiểm tra parser rồi thoát:

```ios
encryption aes 256
authentication pre-share
lifetime 86400
exit
```

Ghi chính xác hash/DH được liệt kê. Help cục bộ liệt kê SHA/MD5 và group 1/2/5; runtime có thể khác. Chưa chọn hash/DH triển khai ở E0. Nếu chỉ có SHA-1/DH5, phải ghi giới hạn thuật toán của mô phỏng, không mô tả là cấu hình bảo mật hiện đại cho production; không tự chuyển DES/3DES/MD5 để làm PASS.

Nếu help có các keyword tương ứng, tại global config thử:

```ios
crypto ipsec transform-set E0ONLY esp-aes 256 esp-sha-hmac
```

Nếu vào `(cfg-crypto-trans)#`, gõ `mode ?` và ghi có tunnel/transport hay không; không bắt buộc submode này phải tồn tại trong PT. Dùng `end`, `configure terminal` để chắc chắn về global config trước nhóm tiếp:

```ios
crypto map E0ONLY 901 ipsec-isakmp
```

Chỉ tại `(config-crypto-map)#`, thử từng dòng:

```ios
set peer ?
set transform-set ?
match address ?
set pfs ?
```

Nếu transform-set E0ONLY đã tạo thành công, thử `set transform-set E0ONLY`. Không nhập peer/PSK/ACL thật. `end`, `configure terminal`, `interface Serial0/3/0` **chỉ nếu cổng này tồn tại trên router PoC** (nếu không, dùng Gi0/0), rồi gõ `crypto map ?` để kiểm tra help gắn map; không thực hiện `crypto map E0ONLY` trên interface.

Tại EXEC `#`, thu:

```ios
show crypto isakmp policy
show crypto map
show crypto isakmp sa
show crypto ipsec sa
show running-config
```

SA rỗng ở E0 là bình thường: chưa cấu hình hai đầu/traffic. Chỉ E2 mới chứng minh IKE SA, IPsec inbound/outbound SA và counters encrypt/decrypt tăng ở cả hai router.

## 4. GRE over IPsec — kiểm tra riêng lớp GRE và lớp bảo vệ

Trở lại Tunnel901 trên PoC, giữ shutdown:

```ios
configure terminal
interface Tunnel901
shutdown
tunnel mode gre ip
```

Ở `(config-if)#`, thử help từng dòng `tunnel source ?`, `tunnel destination ?`, `tunnel protection ?`. Không cần IP/source/destination thật ở E0. Tại global config thử `access-list 199 permit gre ?` (help, không tạo ACL hoàn chỉnh).

GRE over IPsec cần một trong hai cách đã xác minh: IPsec profile/tunnel protection; hoặc crypto map trên interface WAN với selector GRE giữa hai peer public. Nếu thiếu profile nhưng có crypto map + GRE selector, ghi **ứng viên GRE over IPsec qua crypto map**, chờ thử hai đầu ở E2. GRE up/up hay ping GRE đơn thuần không đủ xác nhận mã hóa. Cơ chế GRE được IPsec bảo vệ và routing multicast được mô tả trong [Cisco GRE/IPsec](https://www.cisco.com/c/en/us/support/docs/security-vpn/ipsec-negotiation-ike-protocols/41940-dmvpn.html); đây không phải bằng chứng PT hỗ trợ đầy đủ.

## 5. Kết quả khảo sát và mẫu trả về

| Capability | Khảo sát offline | Runtime PoC hiện tại |
|---|---|---|
| securityk9 / c2900 | Có keyword trong CLI_routerIOS15.htm | Chưa thử |
| IKEv2 | Không tìm thấy trong hai bảng CLI router | Chưa thử sau kiểm tra license |
| VTI / IPsec profile / tunnel protection | Không thấy; Tunnel help chỉ ghi GRE/IPv6 ISATAP | Chưa thử |
| IKEv1 policy, PSK, AES, transform-set, crypto map | Có trong CLI_routerIOS.htm | Chưa thử |
| `show crypto isakmp/ipsec sa` | Có trong CLI_routerIOS.htm | Chưa thử; chưa có SA |
| GRE | Có tunnel mode gre ip | Chưa thử |
| GRE được IPsec mã hóa | Có các thành phần CLI; chưa chứng minh phối hợp | Chưa thử; không coi là PASS |

Nguồn cục bộ đã đọc: `D:/Cisco Packet Tracer 8.2.2/help/default/CLI_routerIOS.htm` (crypto global, ISAKMP, Crypto Map, Tunnel modes) và `CLI_routerIOS15.htm` (license và Tunnel mode). Tài liệu IOS15 không liệt kê crypto đầy đủ như bảng router chung; **sự vắng mặt trong help không đủ kết luận unsupported**. Tài liệu VTI của [Cisco IOS](https://www.cisco.com/en/US/docs/ios-xml/ios/sec_conn_vpnips/configuration/15-2s/sec-ipsec-virt-tunnl.html) dùng để phân biệt chức năng VTI với crypto map, không suy diễn support của simulator.

Gửi bảng ngắn: model/version; securityk9 trước/sau; IKEv2 có/không; VTI/profile có/không; IKEv1 policy/hash/DH; transform-set; crypto map; GRE; các lệnh show. Với lỗi, giữ cả dòng lệnh, prompt và dấu `^`. Không cần debug hàng loạt.

Kết thúc: không lưu các object E0ONLY/901 vào main topology; giữ chúng trong PoC để đối chiếu hoặc đóng PoC mà không lưu thay đổi thử nghiệm sau activation. Chưa reload, đổi license hoặc gắn crypto map trên bốn Edge đang chạy.
