---
name: write-bdd
description: >-
  Bước 03 — viết, bổ sung hoặc review file Gherkin (.feature) làm living docs từ Business Rules của spec đã ready;
  mỗi Rule gắn đúng một @BR-ID lấy từ spec, mỗi Scenario gắn tag loại test (@api/@web/@integration) cho bước 07.
  Dùng khi: spec vừa ready, cần thêm Rule/scenario cho feature có sẵn, hoặc review chất lượng .feature.
  Trigger: "viết BDD", "viết feature file", "Gherkin", "kịch bản BDD", "living docs", "review feature file".
  KHÔNG dùng khi: spec chưa ready (→ 02), sinh step definitions (→ 07), đặt rule mới không có trong spec (→ 01/02).
model: claude-sonnet-5-5
---
# Step 03: Write-BDD — Living Docs Gherkin

## 0. Chọn luồng
- **Tạo mới:** spec ready, feature chưa có `.feature`.
- **Bổ sung:** thêm/sửa Rule hoặc scenario cho `.feature` có sẵn (thường sau khi spec đổi).
- **Review:** chấm chất lượng một `.feature` theo 8 tiêu chí; chỉ sửa khi user yêu cầu.

## 1. Gate (tạo mới & bổ sung)
`docs/agentic-workflow/specs/<doc-id>.md` phải có `status: ready`. Thiếu hoặc `draft` → DỪNG, báo user hoàn tất `02-write-spec`.
Feature không tự tạo rule hay ID: BR/NFR lấy nguyên từ spec; ADR chỉ được nhắc trong comment.

## 2. Quy ước bắt buộc
- Đường dẫn: `features/<module>/<sub-module>/<ten-tinh-nang>.feature` (kebab-case, không dấu).
- Ngôn ngữ: keyword tiếng Anh (`Feature`, `Rule`, `Background`, `Scenario`, `Scenario Outline`, `Examples`, `Given/When/Then/And/But`), nội dung step tiếng Việt.
- Tag:

| Tag | Đặt ở | Khi nào |
|---|---|---|
| `@BR-<SLUG>-NN` | dòng ngay trên `Rule:` — đúng 1 tag mỗi Rule; mỗi BR-ID chỉ một Rule trong toàn bộ `features/` | Luôn luôn |
| `@api` / `@web` / `@integration` | dòng ngay trên mỗi `Scenario` — loại test mà `07-gen-steps` sẽ sinh glue code | Luôn luôn |
| `@NFR-<SLUG>-NN` | Feature/Rule riêng cho yêu cầu phi chức năng, không trộn vào rule nghiệp vụ | Khi NFR cần kịch bản |
| `@story-<KEY>` | dòng trên `Feature:` | Khi có tracker |
| ADR | comment `# ADR-<SLUG>-NN: …` | Không bao giờ dùng làm tag |

- Chọn loại test: `@api` khi hành vi kiểm được qua API/service (mặc định khi phân vân); `@web` chỉ khi hành vi nằm ở giao diện; `@integration` khi cần hệ thống ngoài thật (DB, queue, provider).

## 3. Tạo mới — đi từng rule
1. Đọc spec §3: mỗi BR → một `Rule:` gắn `@BR-…` của nó.
2. Scenario lấy hạt giống từ ví dụ ✅/❌ dưới BR đó: mỗi ví dụ ít nhất một scenario; không thêm hành vi ngoài spec. Ví dụ quá mơ hồ để viết scenario rõ ràng → ghi câu hỏi cho user, không tự bịa.
3. Viết theo 8 tiêu chí (tóm tắt dưới đây, chi tiết và ví dụ đúng/sai ở `references/gherkin-rules.md`).
4. Chạy kiểm tra ở root dự án: `bash scripts/check-bdd-tracing.sh <doc-id>` (Windows: `scripts/check-bdd-tracing.ps1 -DocId <doc-id>`). Exit 0 là đạt; lỗi → sửa `.feature` rồi chạy lại. Script kiểm: mỗi Rule đúng một `@BR`, BR không trùng giữa các Rule, mọi `@BR/@NFR` có trong spec, không có tag `@ADR`, mọi BR của doc-id đã có Rule.

## 4. Bổ sung
Đọc `.feature` hiện có + phần spec thay đổi (nhãn Thêm mới / Thay đổi / Xóa):
- Thêm mới → Rule mới với BR mới.
- Thay đổi → sửa scenario của Rule mang BR đó; giữ nguyên BR-ID.
- Xóa → bỏ Rule đó và báo user.
Chạy lại script ở bước 3.4.

## 5. Review
Chấm từng tiêu chí; mỗi vi phạm ghi `file:dòng`, tiêu chí bị vi phạm, đề xuất viết lại.

## 6. Báo cáo
| Rule (BR-ID) | Số scenario | Ví dụ ✅/❌ đã phủ | Tag loại test |
|---|---|---|---|

Kèm lệnh kiểm tra + exit code, và các câu hỏi còn mở. Bước tiếp: `04-write-technical-design`.

## 8 tiêu chí chất lượng scenario
1. **Bám đúng rule** của nó, không lan sang chuyện khác.
2. **Declarative, không imperative** — mô tả hành vi nghiệp vụ, không liệt kê thao tác từng bước.
3. **Một cặp When → Then chính** mỗi scenario; giữ dữ liệu minh họa rule (số lượng, thời hạn), bỏ dữ liệu tùy tiện (mã, tên cụ thể không liên quan); không nhồi dữ liệu kỹ thuật (null, ký tự đặc biệt, mã lỗi).
4. **Mọi scenario nằm trong một `Rule`** — không có scenario mồ côi.
5. **Scenario Outline chỉ khi luồng Given-When-Then giống hệt 100%** và cần nhiều ví dụ cho cùng một chính sách; không gộp luồng thành công với thất bại.
6. **Ý định nghiệp vụ, không phụ thuộc UI** — không "bấm nút", "mở màn hình".
7. **Keyword tiếng Anh, step tiếng Việt**, rõ ràng, dễ hiểu.
8. **Đúng và đủ**, không chạy theo số lượng scenario.
