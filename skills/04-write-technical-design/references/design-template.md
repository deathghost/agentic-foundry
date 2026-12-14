# Mẫu tech-design — `docs/agentic-workflow/tech-designs/<doc-id>.md`

Mục không áp dụng ghi một dòng `N/A – <vì sao>`.

````markdown
---
doc-id: yyyy-MM-dd-<feature-slug>   # trùng doc-id của spec
status: draft
spec: docs/agentic-workflow/specs/<doc-id>.md
---
# Tech Design: <Tên tính năng>

## 1. Bối cảnh & phạm vi
<2–4 câu: thiết kế này giải quyết BR/NFR nào (tham chiếu ID, không chép lại), phạm vi kỹ thuật.>

## 2. System Context
<Chỉ khi chạm ≥2 component/service hoặc tích hợp ngoài; nếu không: N/A – gói trong 1 component.>
```mermaid
flowchart LR
  Client --> API[order-api] --> DB[(orders)]
  API --> PSP[Cổng thanh toán]
```

## 3. Quyết định kiến trúc (ADR)
### ADR-<SLUG>-01: <Tên quyết định>
- **Quyết định:** <cụ thể: vị trí file, chữ ký hàm, schema…>
- **Lý do:** <1–2 câu>
- **Trade-off chấp nhận:** <đổi lại mất gì>
- **Thực thi:** BR-<SLUG>-01, NFR-<SLUG>-01

## 4. Component Design
| Component | Trách nhiệm | File | BR/ADR |
|---|---|---|---|

## 5. API Contracts
<Endpoint/hàm/event: input, output, lỗi. Ví dụ request/response khi có HTTP.>

## 6. Data Flow & dữ liệu
<Luồng chính; sequenceDiagram khi có nhiều bước/bất đồng bộ. Thay đổi schema + chiến lược migration (expand & contract).>

## 7. Thiết kế UI
<Chỉ khi có màn hình: link design, bảng Màn hình | Mục đích | BR liên quan | Node design. Không có: N/A – không có màn hình.>

## 8. Impact Analysis
<Chỉ khi sửa tính năng có sẵn.>
| Khu vực | Ảnh hưởng | Rủi ro | Lý do |
|---|---|---|---|

## 9. Risks
| Rủi ro | Khả năng | Tác động | Giảm thiểu |
|---|---|---|---|

## 10. Rejected Alternatives
| Phương án | Vì sao loại (trade-off) |
|---|---|

## 11. Implementation Map
| # | File | Tạo/Sửa | Nội dung | BR/ADR |
|---|---|---|---|---|
| 1 | `internal/domain/x.go` | Tạo | <…> | ADR-<SLUG>-01, BR-<SLUG>-01 |

## 12. Open Questions
| # | Câu hỏi | Blocking? | Owner | Resolution |
|---|---|---|---|---|
````
