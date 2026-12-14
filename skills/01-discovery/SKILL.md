---
name: discovery
description: >-
  Bước 01 — tinh chỉnh PRD/Idea brief thành User Stories + Business Rules + Examples (✅/❌/❓) bằng Three Amigos
  (Product/Dev/Tester) chạy trong 3 subagent ngữ cảnh mới. Không viết code, không ghi tài liệu cho user.
  Dùng khi: user đưa PRD/brief/ý tưởng, muốn làm tính năng mới, hoặc thêm/đổi business rule hay validation nghiệp vụ.
  Trigger: "PRD", "brief", "ý tưởng", "làm tính năng", "bắt đầu feature", "thêm rule nghiệp vụ", "three amigos",
  "refine yêu cầu". KHÔNG dùng khi: spec đã ready và cần thiết kế (→ 04), hoặc sửa lỗi/việc vặt không đổi hành vi nghiệp vụ.
model: claude-opus-5-5
---
# Step 01: Discovery — Tinh chỉnh yêu cầu

**HARD GATE:** Không viết code, scaffold hay gọi skill triển khai cho tới khi tinh chỉnh xong và user đồng ý chuyển sang spec. Gate không có ngoại lệ theo độ "đơn giản", deadline, hay kiểu "code trước, bổ sung spec sau". User giao quyền ("anh quyết đi", "tin bạn") thì câu trả lời vẫn là đi theo gate; chỉ quyết định trực tiếp của chính user mới bỏ được pipeline.

## Checklist (mỗi mục một todo, làm theo thứ tự)
1. Lấy nội dung brief
2. Khám codebase
3. Three Amigos (3 subagent)
4. Hợp nhất & giải quyết ❓
5. Chuyển sang `02-write-spec`

## 1. Lấy nội dung brief — No content, no refinement
- Brief là text trong hội thoại → dùng luôn. Là link (Confluence, Docs…) → fetch bằng tool có sẵn. Không fetch được → yêu cầu user dán nội dung và **dừng chờ**.
- Tiêu đề trang, URL, hay câu tóm tắt một dòng của user **không phải** brief. Không tạo "brief tạm" để refine trước rồi ghép nội dung thật sau.
- "Tôi hiểu domain này" là cảm giác của việc bịa, không phải ngoại lệ. User bảo "cứ làm, đừng chờ" là cho phép làm nhanh, không cho phép bịa nội dung.
- Ghi lại link PRD và link design (Figma…) nếu có để chuyển cho 02/04. Mockup là ngữ cảnh, không phải brief: hành vi trong mockup vẫn đi qua Three Amigos.

## 2. Khám codebase (bắt buộc, trước Three Amigos)
Ba amigo chạy với ngữ cảnh mới: chúng không thấy hội thoại lẫn codebase. Bạn phải khám trước rồi đưa kết quả cho chúng.
- Dispatch `agents/codebase-explorer.md` (tier `fast`) đọc các module brief chạm tới, hành vi hiện có, commit gần đây.
- Quét rule đã có: `grep -rn "@BR-" features/` và `grep -rn "BR-" docs/agentic-workflow/specs/` ở các module liên quan. Mỗi rule sắp refine sẽ được đánh dấu **Thêm mới / Thay đổi / Xóa** so với rule đã có; không có living docs → ghi nhận và đi tiếp.
- Viết bản tóm tắt dạng text: hành vi hiện tại, module liên quan, ràng buộc, convention, rule đã có.
- Brief gồm nhiều feature độc lập → trình bảng tách (tên, phạm vi 1 dòng, thứ tự build; mỗi phần ship được end-to-end, không chia theo tầng) và chờ user duyệt. Refine cả brief một lần, rồi chia kết quả cho từng phần.

## 3. Three Amigos — 3 subagent ngữ cảnh mới (tier `balanced`)
Dispatch **3 subagent read-only, độc lập, song song**. Mỗi subagent chỉ nhận nội dung brief + bản tóm tắt codebase, không nhận hội thoại.
- **Không tự đóng 3 vai.** Ngữ cảnh của bạn đã nhiễm giả định từ hội thoại; bạn không nhìn thấy giả định của chính mình.
- **Không gộp 3 góc nhìn vào 1 agent.** Một agent tự hòa giải các phát hiện của nó; mâu thuẫn giữa 3 agent độc lập mới là thứ cần tìm.
- Không chạy được 3 subagent (nền tảng không hỗ trợ, thiếu thời gian) → nói rõ với user và để user chọn giữa chờ và một lượt nông được dán nhãn rõ. Không âm thầm hạ chất lượng.

| Amigo | Câu hỏi thường trực | Tìm gì |
|---|---|---|
| Product | "Hành vi này có đúng ý định kinh doanh?" | Giá trị, Must vs Out of scope, tiêu chí thành công; phán xử khi ví dụ mâu thuẫn rule |
| Developer | "Rule này khả thi và nhất quán với hệ thống hiện tại?" | Rule mâu thuẫn nhau hoặc với hành vi đã ship, ví dụ "trông nhỏ nhưng đắt", đề xuất đơn giản hóa giữ nguyên giá trị |
| Tester | "Rule này gãy ở đâu?" | Biên (0, đúng hạn, trùng lặp), trạng thái bất thường (khóa giữa phiên, thao tác đồng thời), rule không viết được ví dụ pass/fail rõ ràng |

Mỗi amigo trả về phát hiện theo góc nhìn + Examples đúng định dạng:
```
- ✅ Tài khoản đã xác thực tạo đơn hợp lệ → đơn được tạo
- ❌ Tài khoản chưa xác thực tạo đơn → từ chối, hướng dẫn xác thực
- ❓ Tài khoản bị khóa giữa phiên thì sao? [NEEDS CLARIFICATION]
```
**Ví dụ diễn đạt ý định nghiệp vụ, không phải thao tác UI.** "Nút bị disable", "popup hiện ra", "field read-only" → viết lại thành điều kiện/kết quả nghiệp vụ ("hóa đơn đã phát hành không được điều chỉnh"). Trạng thái nghiệp vụ ("đã phát hành", "bị khóa") là tiền điều kiện hợp lệ.

## 4. Hợp nhất & giải quyết ❓
1. Gộp 3 kết quả thành Rules + Examples (bỏ trùng, ghi amigo nào nêu). Mỗi ví dụ nằm dưới đúng rule nó minh họa; ví dụ không thuộc rule nào nghĩa là thiếu rule → nêu thành ❓.
2. Mỗi ❓ và mỗi mâu thuẫn giữa các amigo → hỏi user dạng nhiều lựa chọn, đánh dấu phương án bạn khuyên bằng "(recommend)" kèm lý do. **Không tự quyết một quyết định nghiệp vụ.**
3. Lặp tới khi không còn ❓ chặn. ❓ đã giải → thành ✅/❌ hoặc chuyển sang Out of scope.

## 5. Chuyển sang 02-write-spec
1. Hỏi: "Tinh chỉnh xong — chuyển sang viết spec chưa?"
2. User đồng ý → ghi toàn bộ kết quả vào file chuyển tiếp `.agentic/discovery/<yyyy-MM-dd>-<feature-slug>.md` ở root dự án: User Stories, Rules (mỗi rule kèm ✅/❌ ngay dưới), nhãn Thêm mới/Thay đổi/Xóa, Out of scope, link PRD/design. File này chống mất ngữ cảnh giữa hai bước; không commit (thêm `.agentic/` vào `.gitignore` nếu chưa có), không cần trình nội dung cho user.
3. Brief nhiều phần → mỗi phần một file; chuyển phần đầu tiên theo thứ tự đã duyệt và liệt kê các phần còn lại để user chạy 02 lần lượt.
4. Gọi `02-write-spec` với file đó. Không gọi skill nào khác.

## Red flags — dừng lại
| Ý nghĩ | Thực tế |
|---|---|
| "Tiêu đề + một dòng của user là đủ" | Đó là bịa nội dung. Lấy brief thật. |
| "User bảo cứ làm, không cần chờ" | Cho phép nhanh, không cho phép bịa. Chờ ở bước xin brief. |
| "Tôi hiểu domain, tự đóng 3 vai cũng như nhau" | Ngữ cảnh đã nhiễm. Dùng 3 subagent. |
| "Một agent gộp 3 góc nhìn cho nhanh" | Mất mâu thuẫn giữa các góc nhìn — chính là giá trị cần tìm. |
| "Việc nhỏ, code trước bổ sung spec sau" | Gate không có ngoại lệ theo kích thước. Bổ sung sau là bỏ qua. |
| "User nói 'anh quyết đi' nên tôi bỏ qua được" | Quyết định được giao vẫn theo gate. |
