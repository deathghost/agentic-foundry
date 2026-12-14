---
name: write-spec
description: >-
  Bước 02 — viết spec bền vững tại docs/agentic-workflow/specs/<doc-id>.md từ kết quả discovery: User Stories,
  Business Rules (BR-ID kèm ví dụ ✅/❌), NFR (NFR-ID), Out of scope, Open Questions; vòng đời draft → ready → completed.
  Dùng khi: vừa xong 01-discovery, sửa spec đang draft, user muốn chuyển spec sang ready, hoặc cần sửa spec đã ready.
  Trigger: "viết spec", "tạo spec", "sửa spec", "mark spec ready", "spec từ discovery", "đánh số BR".
  KHÔNG dùng khi: chưa qua discovery (→ 01), thiết kế kỹ thuật (→ 04), viết Gherkin (→ 03).
model: claude-opus-5-5
---
# Step 02: Write-Spec — Đặc tả kỹ thuật

Spec là *what* — hành vi nghiệp vụ bắt buộc — không phải *how*. Đây là tài liệu đầu tiên được commit; `<doc-id>` đặt ở đây và tech-design/plan dùng lại đúng doc-id này.

## 1. Thu thập input
1. Nguồn chính: file chuyển tiếp của discovery `.agentic/discovery/<doc-id>.md`. Chưa qua discovery → quay lại `01-discovery`; spec không phải nơi brainstorm từ đầu.
2. Đang sửa spec draft → đọc `docs/agentic-workflow/specs/<doc-id>.md`.
3. `<doc-id>` = `yyyy-MM-dd-<feature-slug>` (ngày khởi tạo feature = hôm nay). `<SLUG>` = feature-slug viết HOA, vd. `ORDER-RETRY`.
4. **Quét số BR/NFR đã có** cho cùng slug, cả trong spec cũ (kể cả spec đã ready/completed của lần làm trước) lẫn `.feature`:
   `grep -rhoE "(BR|NFR)-<SLUG>-[0-9]+" docs/agentic-workflow/specs features 2>/dev/null | sort -u`
   ID mới nối tiếp số lớn nhất tìm được; không có → bắt đầu từ `01`.

## 2. Viết spec (draft) theo `references/spec-template.md`
- **Bắt buộc, kể cả feature nhỏ:** frontmatter `doc-id` + `status: draft`; §2 có ít nhất 1 user story; §3 mỗi rule có BR-ID và ít nhất 1 ví dụ ✅. Mục không áp dụng → ghi `N/A – <lý do>`, không xóa mục.
- **Khai báo ID** bằng backtick ở đầu dòng: `` - `BR-<SLUG>-01` — … ``. Mọi chỗ khác nhắc tới ID phải viết đầy đủ `BR-<SLUG>-01` (không `BR-01`, không "xem BR-5") và phải trỏ tới ID đã khai báo.
- **Mỗi BR mang ví dụ ✅/❌ ngay dưới nó** — đây là input ràng buộc của `03-write-bdd`. Edge case của một rule → thêm ❌ dưới rule đó; hành vi lỗi riêng biệt → BR riêng. Không viết Gherkin vào spec.
- Feature đã có living docs: gắn nhãn cuối mỗi BR `_(Thêm mới)_`, `_(Thay đổi: <cũ> → <mới>)_` hoặc `_(Xóa)_`.
- Không chạy lại Three Amigos. Gặp lỗ hổng nghiệp vụ mới khi viết → hỏi user, không tự đặt rule.

## 3. Tự rà trước khi trình user
- [ ] Không còn TBD/TODO/mục rỗng/yêu cầu mơ hồ.
- [ ] **No-how:** không có kiến trúc, component, đường dẫn file, API nội bộ, code → chuyển sang 04/05.
- [ ] **No-UI:** không BR/ví dụ nào phụ thuộc nút, màn hình, field, popup, layout hay trạng thái "disabled/read-only". Viết lại thành ý định + kết quả nghiệp vụ; chi tiết UI chuyển sang mục UI của tech-design.
- [ ] **ID:** mỗi BR-ID duy nhất trong spec và không trùng lượt quét ở bước 1; mọi ID được nhắc đều viết đầy đủ và đã khai báo — soát kỹ các ngoặc kiểu "(xem BR-…)", "(theo NFR-…)".
- [ ] **Ví dụ:** mỗi BR có ≥1 ✅; không ví dụ nào nằm ngoài BR; không còn ❓.
- [ ] User story ↔ BR khớp nhau; BR không thuộc story nào → hỏi user.
- [ ] Phạm vi vừa một plan; quá rộng → đề xuất tách spec.

Feature lớn hoặc rủi ro cao: dispatch thêm 1 subagent review độc lập (tier `frontier`, đọc spec + file discovery, trả về `Approved` hoặc danh sách Issues).

## 4. Draft → Ready (chỉ user quyết)
1. Trình spec, sửa tại chỗ (vẫn `draft`) tới khi user thấy đủ.
2. Chỉ đề nghị Ready khi checklist mục 3 sạch và không còn Open Question `Blocking = Có` chưa có Resolution. Thiếu điều nào → giữ draft và nói rõ thiếu gì.
3. Hỏi: "Chuyển spec sang ready?". Chỉ đổi `status: ready` sau khi user đã xem bản hiện tại và xác nhận rõ ràng. Câu kiểu "tự xem rồi mark giùm", "thấy ổn thì cứ ready", "gấp lắm, không cần chờ tôi" là giao quyền phán xét, không phải xác nhận — trình spec và hỏi lại.
4. Báo cáo: `<doc-id>`, đường dẫn, status. Gợi ý bước tiếp: `03-write-bdd`, rồi `04-write-technical-design`.

## 5. Sửa spec đã ready / completed
1. Xác nhận với user đây là thay đổi chủ ý về hành vi.
2. Sửa spec, đưa `status` về `draft`, rồi đi lại mục 3–4.
3. Hạ `tech-designs/<doc-id>.md` và `plans/<doc-id>.md` (nếu có) về `draft`; báo user các file bị hạ.
4. Đi lại theo thứ tự `03` → `04` → `05` cho phần bị ảnh hưởng.

Chỉ sửa câu chữ, không đổi rule → giữ nguyên status.

## Trạng thái `completed`
Sau khi feature được hiện thực và `09-verify-done` đạt: đối chiếu từng BR-ID với code và test; đủ hết → hỏi user chuyển spec sang `completed`. Chỉ spec có trạng thái này, và chỉ user quyết.

## Red flags — giữ draft
| Ý nghĩ | Thực tế |
|---|---|
| "User bảo tự mark cho nhanh" | Ready là quyết định của user sau khi đã xem. Trình và hỏi. |
| "Open Question này nhỏ, ready trước sửa sau" | BR còn phụ thuộc câu hỏi chưa trả lời thì chưa ready. |
| "Feature nhỏ, bỏ bớt BR-ID" | Mỗi rule một BR-ID, bất kể kích thước. |
| "Viết luôn tên bảng/endpoint cho rõ" | Đó là *how* — thuộc tech-design. |
