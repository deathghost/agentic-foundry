# Review checklist (dùng chung cho task reviewer 06b, reviewer 08 và agents/*-reviewer.md)

## Mức độ
| Mức | Định nghĩa | Ví dụ |
|---|---|---|
| **Critical** | Sai hành vi nghiệp vụ, mất/hỏng dữ liệu, lỗ hổng bảo mật, gap trace-coverage, code không build | Retry lần 4 vẫn chạy trái BR; SQL nối chuỗi từ input; BR không có test |
| **Important** | Lỗi sẽ gây sự cố hoặc nợ lớn: thiếu xử lý lỗi/biên, test không assert, vi phạm kiến trúc trong rules, lint fail | Nuốt lỗi; test chỉ gọi hàm không kiểm kết quả; domain import tầng infra |
| **Minor** | Không đổi hành vi: tên, cấu trúc nhỏ, comment, trùng lặp nhỏ | Tên biến mơ hồ; hàm hơi dài |

Không thổi phồng mức: Minor không thành Important vì "nên làm". Không hạ mức để cho qua.

## Trục 1 — Spec / BR / ADR
- Mỗi BR trong phạm vi: hiện thực đúng giá trị và biên trong spec (✅/❌), có test chứng minh, có comment trace.
- Mỗi ADR: code tuân theo quyết định; không lén dùng phương án đã bị loại.
- Global Constraints và NFR được tôn trọng.
- Không làm thừa: không hành vi, endpoint, cờ, dependency mà spec/plan không yêu cầu.
- Không làm thiếu: mọi task/bước của plan trong phạm vi đều có mặt.
- `.feature` (nếu có) khớp hành vi hiện thực.

## Trục 2 — Chất lượng code
- **Đúng:** xử lý lỗi rõ ràng (không nuốt lỗi), biên (rỗng, 0, max, trùng), đồng thời (race, deadlock), tài nguyên được đóng.
- **Bảo mật:** không secret cứng; input được validate; truy vấn tham số hóa; không log dữ liệu nhạy cảm; phân quyền đúng.
- **Hiệu năng:** không N+1, không vòng lặp gọi I/O không cần, có index cho truy vấn mới.
- **Kiến trúc:** đúng tầng theo `rules/_common/architecture-and-testing.md`; interface chỉ khi có ≥2 hiện thực hoặc ranh giới test.
- **Ngôn ngữ:** theo `rules/<lang>.md` (anti-pattern cấm); linter kèm config sạch.
- **Migration:** expand & contract, có đường lùi, không khóa bảng lớn.

## Test
- Test được viết trước (có bằng chứng FAIL ở bước RED trong report).
- Assertion cụ thể vào hành vi; không chỉ "không lỗi".
- Phủ happy path, biên, nhánh lỗi của BR.
- Không mock collaborator nội bộ; chỉ thay ranh giới ngoài (network, clock, provider).
- Không `skip`/`only`/`t.Skip` bỏ quên; không phụ thuộc thứ tự hay thời gian thực.

## Định dạng finding
`[Mức] file:dòng — vấn đề — BR/ADR/rule liên quan — cách sửa`
Yêu cầu không kiểm được từ diff → `⚠️ Không kiểm được từ diff: <yêu cầu> — <vì sao>`.
