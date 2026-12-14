---
name: write-technical-design
description: >-
  Bước 04 — thiết kế giải pháp tại docs/agentic-workflow/tech-designs/<doc-id>.md: khám codebase, phân tích ảnh hưởng,
  hội tụ về MỘT phương án (ADR-ID kèm lý do và trade-off), component, API contract, data flow, rủi ro, implementation map;
  feature có màn hình thì có thêm mục UI. Dùng khi: spec đã ready (nên có .feature) và cần chốt cách làm.
  Trigger: "thiết kế kỹ thuật", "technical design", "solution design", "ADR", "API contract", "sequence diagram",
  "impact analysis". KHÔNG dùng khi: spec chưa ready (→ 02), lập plan task (→ 05), viết code (→ 06).
model: claude-opus-5-5
---
# Step 04: Write-Technical-Design — Thiết kế giải pháp

## Nguyên tắc
- **Tài liệu là sản phẩm:** người team khác đọc phải hiểu và review được. Viết tiếng Việt; thuật ngữ, code, tên API giữ tiếng Anh.
- **Dài theo độ phức tạp:** không có bản mini/full. Mục không liên quan → `N/A – <vì sao>`, không viết cho có.
- **Hội tụ về một phương án.** Tự cân nhắc các hướng (đơn giản vs bền vững) rồi đề xuất MỘT; không đưa bảng so sánh để user chọn, không hỏi "chọn phương án nào". Phương án bị loại ghi ở mục Rejected Alternatives như lý do bạn đã cân nhắc.
- **Mỗi quyết định có Lý do + trade-off chấp nhận** (1–2 câu). Quyết định không có lý do thì không vào tài liệu.
- **Cụ thể:** đường dẫn file, tên hàm, contract thật. Điều chưa biết → Open Question có owner; không "TBD", "xử lý edge case", "thêm validation".
- **Ngắn gọn:** tham chiếu spec/BDD thay vì chép lại; ưu tiên bảng và gạch đầu dòng.
- **Deep module:** chỉ thêm interface/lớp trừu tượng khi có ≥2 hiện thực thật hoặc ranh giới test rõ ràng (`rules/_common/architecture-and-testing.md`).

## 0. Readiness gate
1. Tìm spec theo slug/doc-id; spec phải `status: ready`. Không có → về `02-write-spec`; còn draft → nhắc user hoàn tất 02 rồi quay lại.
2. Kiểm tra mềm BDD: `grep -rl "@BR-<SLUG>-" features/`. Chưa có → khuyên chạy `03-write-bdd` trước (user có thể bỏ qua). BR chưa có scenario → ghi thành Open Question, không thiết kế vòng qua nó.

## 1. Hiểu yêu cầu
Đọc spec (BR, NFR, Out of scope, Open Questions) và `.feature`. Liệt kê BR/NFR mà thiết kế phải đáp ứng.

## 2. Khám codebase
Dispatch `agents/codebase-explorer.md` (tier `fast`); vùng rộng thì 2–3 explorer song song theo mảng (dữ liệu, API, tích hợp ngoài). Cần biết: pattern đang dùng, module/interface liên quan, convention, test hiện có. Không thiết kế trong chân không.

## 3. Phân tích ảnh hưởng (chỉ khi sửa tính năng có sẵn)
1. File, service, module bị chạm.
2. BR bị ảnh hưởng: `grep -rn "@BR-" features/` ở vùng code thay đổi.
3. Test cần sửa (unit, integration, `.feature`) và tài liệu có thể lỗi thời.
4. Consumer phía sau: API caller, event subscriber, thư viện dùng chung.
5. Bảng rủi ro `Khu vực | Ảnh hưởng | Rủi ro | Lý do` → đưa vào tài liệu.

## 4. Câu hỏi làm rõ
Chỉ hỏi điều spec và codebase không trả lời được mà ảnh hưởng tới thiết kế (ràng buộc hạ tầng, SLA, quyền sở hữu dữ liệu). Gom thành một lượt.

## 5. Thiết kế & viết tài liệu theo `references/design-template.md`
- **ADR-ID** = `ADR-<SLUG>-NN`, nối tiếp số lớn nhất đã có cho slug. Chỉ đặt ADR cho quyết định có điểm hiện thực trong code: `trace-coverage` yêu cầu mỗi ADR có ≥1 trace trong code sản phẩm. Quyết định thuần quy trình ghi vào Risks/Notes.
- Chạm ≥2 component/service hoặc tích hợp ngoài → mục System Context + sơ đồ mermaid (`flowchart` cho kiến trúc, `sequenceDiagram` cho luồng; ASCII khi mermaid không hiển thị được). Gói trong 1 component → `N/A – gói trong 1 component`, không vẽ.
- Feature có màn hình → mục Thiết kế UI: hỏi user link design (Figma…), liệt kê màn hình và mục đích. Chi tiết UI bị loại khỏi spec nằm ở đây.
- **Implementation Map:** file tạo/sửa theo thứ tự hợp lý, mỗi dòng gắn BR/ADR. `05-to-plan` dựa vào bảng này để chia task.

## 6. Tự rà (sửa hết rồi mới trình)
- [ ] Mọi quyết định có Lý do; mọi ADR có điểm hiện thực trong Implementation Map.
- [ ] Mỗi BR trong spec §3 được ít nhất một component/quyết định xử lý (suy ra, không lưu bảng trace).
- [ ] Không mâu thuẫn với spec (phạm vi, NFR, out of scope).
- [ ] Đường dẫn file có thật (brownfield), không bịa.
- [ ] Không còn TBD, "handle edge cases", động từ mơ hồ; Open Question chặn = 0.
- [ ] Một phương án; Rejected Alternatives có trade-off thật.
- [ ] Ngắn gọn: không chép lại spec/BDD; mỗi Lý do ≤ 3 câu.
- [ ] Có màn hình: không màn hình nào còn `(pending)` mà chặn việc hiện thực.

## 7. Trình & Ready
Tạo file với `status: draft`, trình user, sửa tại chỗ. Chỉ user được đổi `status: ready` (cùng quy tắc với 02). Bước tiếp: `05-to-plan`.
Sửa tech-design đã ready → đưa về `draft`, hạ plan cùng doc-id về `draft`, báo user.
