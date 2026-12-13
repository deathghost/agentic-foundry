---
name: write-technical-design
description: Step 4 — Produce solution design at docs/agentic-workflow/tech-designs/<doc-id>.md with ADR-IDs, API contracts, and data flow.
model: claude-opus-5-5
---
# Step 04: Write-Technical-Design — Thiết kế giải pháp

1. **Gate:** Kiểm tra `docs/agentic-workflow/specs/<doc-id>.md` tồn tại và `status: ready`. Khuyến nghị có `.feature` trước.
2. Phân tích không gian giải pháp và **hội tụ về MỘT phương án đề xuất** kèm lý do + trade-off (`ADR-<ID>`). Không đẩy gánh nặng chọn lựa cho user.
3. Tạo `docs/agentic-workflow/tech-designs/<doc-id>.md` (`status: draft`) gồm: System Context (nếu chạm >= 2 service/integration), Component Design, API Contracts, Data Flow, Risks, Rejected Alternatives, Implementation Map.
4. Dừng chờ user review và mark `status: ready`.
