# Mẫu spec — `docs/agentic-workflow/specs/<doc-id>.md`

Mẫu là khung, không phải chỉ tiêu độ dài: feature nhỏ viết mỏng, nhưng không bỏ mục bắt buộc. Mục không áp dụng ghi `N/A – <lý do>`.

````markdown
---
doc-id: yyyy-MM-dd-<feature-slug>
status: draft
prd: <link PRD nếu có>
---
# Spec: <Tên tính năng>

## 1. Overview
<1–2 đoạn: vấn đề, vì sao cần, tác động. Link PRD nếu có — không chép lại nội dung PRD.>
- **In-scope:** <…>
- **Out-of-scope:** <loại trừ rõ ràng>
- **Stakeholders:** <team/vai trò sở hữu, team bị ảnh hưởng>

## 2. User Stories
| ID | User Story (Là …, tôi muốn …, để …) | BR liên quan |
|----|-------------------------------------|--------------|
| US-01 | Là <vai trò>, tôi muốn <hành động>, để <lợi ích> | BR-<SLUG>-01, BR-<SLUG>-02 |

## 3. Business Rules
<Mỗi rule một BR-ID, kiểm được đúng/sai. Ví dụ ✅/❌ nằm ngay dưới rule, diễn đạt ý định nghiệp vụ, không phải thao tác UI.>

- `BR-<SLUG>-01` — <ràng buộc / validation / phép tính cụ thể> _(Thêm mới)_
  - ✅ <trường hợp hợp lệ → kết quả mong đợi>
  - ❌ <trường hợp không hợp lệ / biên → cách hệ thống xử lý>
- `BR-<SLUG>-02` — <…> _(Thay đổi: tối đa 50 → tối đa 80)_
  - ✅ <…>

## 4. NFRs
<Yêu cầu đặt LÊN giải pháp, không phải bản thân giải pháp. Có ngưỡng đo được.>
- `NFR-<SLUG>-01` (Hiệu năng) — <vd. p95 < 300ms với 100k bản ghi>
- `NFR-<SLUG>-02` (Bảo mật/Tuân thủ) — <…>

## 5. Open Questions
<Câu hỏi được giải bằng cách điền Resolution. Dòng Blocking = Có mà chưa có Resolution thì chặn Ready. Quyết định kiến trúc không nằm ở đây (thuộc ADR trong tech-design).>

| # | Câu hỏi | Loại | Blocking? | Owner | Resolution |
|---|---------|------|-----------|-------|------------|
| OQ-01 | <…> | Business / Technical / UX | Có / Không | <ai quyết> | <quyết định hoặc (mở)> |

## 6. Dependencies
| Phụ thuộc | Loại | Trạng thái |
|-----------|------|------------|
| <API X của team Y> | team / API / service / feature / hạ tầng | sẵn sàng / chờ / bị chặn |
````

## Ví dụ một BR tốt và chưa tốt

| Chưa tốt | Tốt |
|---|---|
| `BR-INVOICE-ADJUST-01` — Nút "Điều chỉnh" bị disable khi hóa đơn đã phát hành | `BR-INVOICE-ADJUST-01` — Hóa đơn đã phát hành không được điều chỉnh trực tiếp; chỉ được lập hóa đơn điều chỉnh mới |
| ✅ User bấm Lưu → hiện popup thành công | ✅ Hóa đơn nháp đủ thông tin → được phát hành, nhận số hóa đơn |
| `BR-INVOICE-ADJUST-03` — Gọi API `POST /invoices/{id}/adjust` | (đây là *how*, chuyển sang tech-design) |
