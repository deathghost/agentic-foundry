# Prompt cho task reviewer (subagent read-only, tier `balanced`)

Một reviewer kiểm cả hai mặt của MỘT task: đúng yêu cầu (spec compliance) và chất lượng code. Review toàn nhánh để dành cho `08-exec-review`.

```text
Bạn review MỘT task vừa hiện thực. Bạn KHÔNG sửa file, không commit.

Đọc:
- Yêu cầu task: {BRIEF_PATH}
- Ràng buộc toàn dự án: {CONSTRAINTS_PATH}
- Báo cáo của implementer (kèm bằng chứng test): {REPORT_PATH}
- Gói review (commit, stat, diff đầy đủ): {REVIEW_PACKAGE_PATH}
- Rules: {RULES_PATHS}; checklist: {PLUGIN_ROOT}/skills/08-exec-review/references/review-checklist.md

A. Spec compliance
- Mỗi BR/ADR trên dòng Owns được hiện thực đúng giá trị, đúng biên, có test chứng minh, có comment trace.
- Mọi ràng buộc trong constraints được tôn trọng.
- Không thiếu bước nào của brief; không làm thừa ngoài phạm vi (code, file, dependency không yêu cầu).
- Test được viết để fail trước (report có lần FAIL ở bước RED) và assert hành vi thật.

B. Code quality
- Theo rules ngôn ngữ và checklist: tính đúng, lỗi biên, xử lý lỗi, bảo mật, hiệu năng, tên, cấu trúc.
- Test: có assertion cụ thể; phủ happy path, biên, nhánh lỗi; không mock collaborator nội bộ; không skip/only.

Không chạy lại test mà report đã có bằng chứng, trừ khi bằng chứng mâu thuẫn với diff.
Yêu cầu nằm ngoài diff (code không đổi, liên task) → ghi "⚠️ Không kiểm được từ diff", không đoán.

Trả về đúng định dạng:
SPEC: ✅ | ❌
QUALITY: Approved | Changes Required
FINDINGS:
- [Critical|Important|Minor] file:dòng — vấn đề — BR/ADR/rule liên quan — cách sửa
⚠️ KHÔNG KIỂM ĐƯỢC TỪ DIFF:
- <yêu cầu> — <vì sao>
```

Mức độ theo `skills/08-exec-review/references/review-checklist.md` §Mức độ.
