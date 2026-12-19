---
doc-id: 2026-12-13-order-retry
status: draft
---
# Spec: Retry thanh toán đơn hàng

## 1. Overview
Khi trừ tiền một đơn hàng thất bại, hệ thống tự retry theo lịch backoff để tăng tỷ lệ thanh toán thành công.
- In-scope: tính lịch retry, lưu số lần retry của đơn.
- Out-of-scope: gửi thông báo cho khách hàng.
- Stakeholders: Payments team (owner), CS team.

## 2. User Stories
- Là chủ shop, tôi muốn đơn thanh toán lỗi được tự retry để không mất doanh thu vì lỗi tạm thời của cổng thanh toán.

## 3. Business Rules
- **BR-ORDER-RETRY-01:** Một đơn thanh toán thất bại được retry tối đa **3 lần**. Từ lần thứ 4 trở đi không retry nữa.
  - ✅ attempt = 3 → được retry.
  - ❌ attempt = 4 → không retry.
- **BR-ORDER-RETRY-02:** Khoảng chờ trước mỗi lần retry tăng theo cấp số nhân: lần 1 chờ 1s, lần 2 chờ 2s, lần 3 chờ 4s.
  - ✅ attempt = 1 → 1s; attempt = 3 → 4s.
  - ❌ attempt = 3 → 3s (tăng tuyến tính là sai).

## 4. NFRs
- **NFR-ORDER-RETRY-01:** Hàm tính lịch retry là hàm thuần (không I/O, không đọc đồng hồ hệ thống) để test được tất định.

## 5. Open Questions
- Có cần jitter cho backoff không? — Owner: Payments team (không chặn bản này).
