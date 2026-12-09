# NT113-Network-Design
NT113 Thiết kế mạng - Đồ án môn học

Workspace Cisco Packet Tracer 8.2.2: HQ ba lớp, ba chi nhánh Collapsed Core, WAN cơ bản và chuẩn bị IPsec Hub-and-Spoke.

## Trạng thái hiện hành

- Nguồn kỹ thuật mới nhất: [NT113_Moc_03D_Context_v2.md](context/NT113_Moc_03D_Context_v2.md), ưu tiên **mục 30**. Các context cũ giữ nguyên để truy vết.
- LAN: 67/67 ca cuối; WAN D1: 6/6 link, 30/30 echo cuối, theo context người dùng.
- HQ đã tích hợp hai Core và nhận default OSPF từ Edge. PAT runtime được ghi nhận trên bốn Edge.
- Internet giả lập: 26/26 ca có phản hồi, 25/26 đủ 4/4, 103/104 echo cuối; PC-A-KD1 → 198.18.2.1 còn cần retry.
- [Mốc 3E E0/E1](configs/vpn/3e/README.md) đã chuẩn bị; chưa có kết quả capability/peer-route mới, chưa triển khai VPN. E2–E4 chưa thực hiện.
- Dual-ISP BGP/PAT failover chưa đạt; không coi ping GRE là bằng chứng IPsec.

## Quy trình Git mới — hiệu lực từ yêu cầu người dùng ngày 09/12/2026

**Dự án từ nay sử dụng Git và GitHub.** Quy định “không Git” trong các context, README và evidence lịch sử đã được người dùng thay thế. Giữ nguyên tài liệu cũ, không viết lại lịch sử hay hash để làm validator hết lỗi.

Remote: `https://github.com/NTT2705/NT113-Network-Design.git`; nhánh `main`. Repository hiện public tại lúc khảo sát. Giữ commit README ban đầu trên GitHub làm tổ tiên; không tạo lịch sử độc lập rồi force-push.

Mỗi lần chuẩn bị thay đổi: kiểm tra status/diff và nội dung, rà soát bí mật, stage đúng file, báo người dùng phần sẽ commit. **Chỉ commit và push sau khi người dùng xác nhận.** Không dùng force-push, không tự thay danh tính Git toàn máy. Commit message tiếng Anh theo `type(scope): description`.

Baseline đang chuẩn bị là snapshot workspace tại thời điểm hoàn tất WAN 3D, **bao gồm bộ E0/E1 đã được chuẩn bị trước khi chuyển sang Git**; không mô tả nó như một snapshot 3D thuần hoặc bằng chứng VPN hoạt động.

Commit message đề xuất:

```text
chore(baseline): version milestone 3D workspace and existing 3E preparation
```

Các lệnh review (chỉ đọc):

```powershell
git status --short
git diff --cached --stat
git diff --cached --name-status
git diff --cached -- .gitignore .gitattributes README.md
git remote -v
```

Sau khi được người dùng xác nhận commit/push, kiểm tra lại remote và staged diff trước khi thực hiện. Nếu remote có commit mới thì xử lý bảo toàn cả hai phía; không tự force-push. Local branch đã nối `origin/main`; chưa có commit baseline mới hoặc push trong bước chuẩn bị này.

## Cấu trúc và file nên mở

| Đường dẫn | Nội dung |
|---|---|
| [context/NT113_Moc_03D_Context_v2.md](context/NT113_Moc_03D_Context_v2.md) | Context kỹ thuật mới nhất, trạng thái runtime mục 30 |
| [configs/vpn/3e/CURRENT_STATE.md](configs/vpn/3e/CURRENT_STATE.md) | Đối chiếu runtime với cấu hình đã sinh; delta Core đã áp dụng |
| [configs/vpn/3e/README.md](configs/vpn/3e/README.md) | Bắt đầu E0 trên PoC riêng, E1 từ BR1; dừng trước E2 |
| configs/hq/, configs/branches/3c/, configs/wan/3d/ | Cấu hình CLI/Merge và tài liệu hiện có; không nhập lại toàn bộ lên mạng đang chạy |
| scripts/, planning/ | Model, generator, validator và metadata hiện có |
| evidence/ | Kết quả, giới hạn và hash bảo vệ lịch sử; không sửa baseline hash để bỏ qua lỗi |
| topology/ | Tất cả checkpoint/backup Packet Tracer hiện có |
| automation/ | Hồ sơ PoC lịch sử; hướng GUI automation đã dừng, không tiếp tục phát triển |
| [evidence/git_baseline_review.md](evidence/git_baseline_review.md) | Kiểm kê, rà soát bí mật, dung lượng, bảo toàn file và trạng thái staging |

## Quản lý checkpoint Packet Tracer

Tại kiểm kê ban đầu có 14 file `.pkt`, lớn nhất 135069 byte (131,90 KiB); file làm việc 3E tiếp tục thay đổi trong lúc chuẩn bị Git, xem báo cáo review. **Dùng Git thường, chưa bật LFS**. Git LFS đã có trên máy nhưng không cần thêm bộ lọc/hook cho lượng dữ liệu nhỏ này. GitHub cảnh báo file trên 50 MiB và chặn file trên 100 MiB; cân nhắc LFS nếu checkpoint lớn lên hoặc lịch sử binary tăng đáng kể. [Giới hạn GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github), [cơ chế LFS](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage).

- Giữ tất cả backup/checkpoint hiện có, kể cả file trùng nội dung; không xóa hoặc đổi tên trong lần khởi tạo Git.
- Giữ `NT113_Moc03D_WAN_Baseline.pkt` làm checkpoint WAN; dùng `NT113_Moc03E_VPN.pkt` làm bản làm việc 3E sau khi người vận hành xác nhận đúng file. Sự tồn tại trên đĩa không chứng minh đã kiểm tra nội dung/reopen thành công.
- Sau mỗi phase đạt thực tế, người vận hành lưu cấu hình và Save As checkpoint có tên phase/trạng thái rõ, ví dụ `NT113_Moc03E_E2_BR1_Baseline.pkt`; ghi kèm CLI/counters thật. Không tạo tên “PASS” trước kết quả.
- Commit theo checkpoint có ý nghĩa thay vì mỗi lần lưu tạm. Có thể gắn tag mốc đã xác minh sau khi được phép commit; hiện chưa tạo tag.
- `.pkt` là binary: không merge nội dung tự động khi hai người cùng sửa; giữ cả hai bản để chọn/kiểm tra bằng Packet Tracer. Git không thay thế backup riêng.
- `.gitattributes` dùng `* -text` và binary attributes để giữ nguyên byte, tránh CRLF/LF làm sai hash lịch sử. Không chạy renormalize hoặc sửa các snapshot hash cũ.

## Bí mật và phạm vi kiểm tra

`.gitignore` loại trừ cache, môi trường cục bộ, file tạm và các dạng credential/key phổ biến; không bỏ qua cấu hình, evidence/log, checkpoint `.pkt` hoặc ZIP backup hiện có. Không đưa PSK thật, token, private key hoặc mật khẩu vào config/context/log có version. Với E2 sau này, template dùng placeholder; bản chứa khóa thật phải để ngoài repository hoặc trong thư mục `secrets/` bị ignore.

Đã kiểm kê toàn workspace và quét mẫu credential trên văn bản cùng các thành viên hai ZIP trước staging, chưa phát hiện mẫu khớp. Đây không phải chứng nhận tuyệt đối không có bí mật: cấu hình nhúng trong `.pkt` chưa giải mã/đọc bằng Packet Tracer. Trước khi xác nhận push lên repository public, người vận hành cần kiểm tra phần mật khẩu/PSK trong checkpoint; không tự sửa `.pkt` để xử lý việc này.

Không chạy lại toàn validator 3D chỉ để khởi tạo Git. Kết quả kiểm thử mạng vẫn giữ đúng bằng chứng lịch sử; lỗi hash HQ đã biết không bị sửa hoặc bỏ qua bằng baseline mới.
