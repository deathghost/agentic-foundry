---
paths: ["**/*.css", "**/*.scss", "**/*.pcss", "**/*.vue"]
---
# CSS Architecture, Patterns & Conventions

## 1. Architecture & Design Patterns
- **Design Tokens First:** Mọi màu sắc, spacing, typography, radius, shadow và `z-index` phải dùng CSS Custom Properties (`--color-*`, `--space-*`) — cấm hardcode mã màu hex hoặc magic numbers.
- **Style Isolation:** Dùng `<style scoped>` hoặc CSS Modules; khi dùng utility classes (Tailwind), gom cụm class lặp lại > 3 lần thành component hoặc `@layer components`.
- **Modern Layout:** Dùng CSS Grid cho bố cục 2 chiều và Flexbox cho căn chỉnh 1 chiều; ưu tiên logical properties (`margin-inline`, `padding-block`).

## 2. Conventions & Best Practices
- Giữ độ sâu selector tối đa 3 cấp; ưu tiên class ngữ nghĩa thay vì selector phụ thuộc cấu trúc thẻ HTML.
- Dùng đơn vị tương đối (`rem`, `%`, `em`, `clamp()`) cho typography và spacing co giãn.

## 3. Anti-patterns Cấm
- Dùng `!important`.
- Đặt `z-index` tùy tiện số lớn (`999`, `9999`) ngoài hệ thống token.
- Ghi đè style thư viện ngoài bằng selector toàn cục không giới hạn phạm vi.
