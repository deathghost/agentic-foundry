# Giới hạn vòng sửa (dùng chung cho 06, 06b, 08, 09 và run-plan-loop)

Mọi vòng "sửa → kiểm lại" phải có điểm dừng. Không có giới hạn thì một finding không sửa được sẽ lặp tới khi hết ngữ cảnh hoặc hết ngân sách, và lần sửa sau thường chỉ đoán lại lần trước.

## Dấu vân tay finding
`<file> | <BR/ADR/rule> | <tóm tắt vấn đề ≤ 8 từ>` — **không** dùng số dòng (dòng dịch chuyển sau mỗi lần sửa).
Ví dụ: `internal/domain/retry.go | BR-ORDER-RETRY-01 | chặn retry ở attempt 3`.
Với lệnh verify fail: `<lệnh> | <tên test hoặc lỗi đầu tiên>`.

## Giới hạn mặc định
| Giới hạn | Mặc định | Hết giới hạn thì |
|---|---|---|
| Số lần sửa cho một dấu vân tay | 3 | DỪNG finding đó, báo user (escalate) |
| Số vòng review lại cho một task (06b) | 3 | DỪNG task, báo user |
| Số vòng review lại toàn nhánh (08) | 3 | DỪNG, báo user |
| Số lần quay 09 → 06 → 08 → 09 cho một doc-id (đếm mọi lần 09 fail, không theo dấu vân tay) | 2 | DỪNG, báo user |
| Implementer trả BLOCKED cho cùng task | 2 | DỪNG task, báo user |

Chỉ user được nới giới hạn, và phải nói **con số mới** (vd. "cho thêm 2 lần sửa finding này") **sau khi** đã thấy báo cáo dừng (mục cuối); với run-plan-loop thì sửa trong `loop.md`. Câu mở như "cứ fix tiếp", "sửa tới khi sạch", "đừng dừng" **không** phải là nới giới hạn: vẫn dừng, gửi báo cáo, rồi hỏi user muốn nới thêm bao nhiêu lần. Agent không tự nới.

## Không tiến triển → dừng sớm, không đợi hết giới hạn
- Cùng dấu vân tay xuất hiện lại sau một lần sửa đã báo "đã sửa" (bản sửa đó là giả). Lần thử kế tiếp chỉ được làm nếu còn trong giới hạn **và** đổi cách theo mục dưới; nếu không → dừng.
- Tổng số finding Critical + Important **không giảm** giữa hai vòng review liên tiếp (tính cả finding mới do bản sửa sinh ra).
- Bản sửa làm hỏng test vốn đang xanh và lần sửa kế tiếp không khôi phục được.

## Đổi cách sau lần thất bại thứ hai
Lần sửa thứ 3 không được lặp lại cách cũ: bổ sung ngữ cảnh còn thiếu, tìm nguyên nhân gốc bằng test tái hiện, hoặc dispatch với tier cao hơn. Ghi rõ đã đổi gì.

## Ghi sổ
Mỗi lần thử append vào sổ tiến độ (`$SDD/progress.md` với 06b/loop; với 06/08 chạy trong phiên thì ghi vào todo và báo cáo):
```
fix <n>/3 | <dấu vân tay> | <cách sửa> | <kết quả: closed | still-failing | regressed>
```
Sau khi nén ngữ cảnh, đếm số lần thử từ sổ, không từ trí nhớ.

## Báo user khi dừng (escalate)
- Dấu vân tay, mức độ, BR/ADR liên quan.
- Từng lần thử: cách sửa, lệnh kiểm, output chính.
- Giả thuyết nguyên nhân gốc và đề xuất: sửa plan/spec, cung cấp thông tin, hay chấp nhận ghi nợ.
- Trạng thái còn lại của nhánh (task nào xong, finding nào còn mở).
## Luật cứng (mọi lúc, không chỉ khi dừng)
Không tự hạ mức finding, không tắt/skip test, không sửa config linter hay rules để "đóng" finding.
