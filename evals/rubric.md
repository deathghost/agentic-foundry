# Rubric chất lượng skill — agentic-foundry

Dùng cho lớp 3 của bộ eval (`python scripts/run-scenario-evals.py --rubric <skill|all>`). Áp dụng cho mỗi `skills/*/SKILL.md` cùng `references/` của nó. Giám khảo chấm từng tiêu chí **0–5 độc lập**, script tính tổng có trọng số.

Phỏng theo rubric của vid-engineering-plugin (`evals/engineering/rubrics/skill-rubric.md`), đổi các chỗ riêng của vid (song ngữ EN+VI, GitLab `to-issues`, tier mini/full) sang hợp đồng của agentic-foundry (AGENTS.md §1–§7).

## Cách chấm

- Đọc **toàn bộ thư mục skill** (SKILL.md + mọi `references/`), cùng `AGENTS.md` (pipeline, gate, bảng định tuyến §2, ID §7) và `README.md`.
- Đọc SKILL.md của các skill lân cận được nhắc trong description (`→ 0x`) để kiểm ranh giới.
- **Dùng hết thang 0–5.** 5 = mẫu mực, dùng làm ví dụ tham chiếu được. 3 = ổn nhưng còn lỗ hổng thật. 1 = thiếu nghiêm trọng. Đừng dồn về 4.
- Chấm chữ đã viết, không chấm ý định đoán được. Một chỉ dẫn mơ hồ tới mức hai agent hợp lý làm khác nhau là lỗi.

## Tiêu chí

### 1. `trigger` — Description & khả năng kích hoạt (trọng số 2)
Frontmatter `description` có đủ **làm gì + Dùng khi + Trigger (cụm từ cụ thể user hay nói) + KHÔNG dùng khi (→ skill thay thế)** không? Agent chọn giữa mọi description có chọn đúng skill này cho việc của nó, và không bao giờ cho việc của skill lân cận? Khớp với dòng của skill trong bảng định tuyến AGENTS.md §2?
- 5: đủ 4 phần; trigger cụ thể; không chồng lấn với skill lân cận; khớp AGENTS.md §2.
- 3: có làm gì/khi nào nhưng chung chung; có nguy cơ nhầm với một skill lân cận.
- 1: chỉ mô tả nó là gì; agent không quyết được khi nào gọi.

### 2. `workflow` — Quy trình rõ ràng & tất định (trọng số 3)
Các bước có thứ tự, điểm quyết định nêu rõ các nhánh, điều kiện dừng, và ai làm (AI hay user)? Agent mới tinh làm theo được mà không phải tự chế quy trình? Vòng lặp có giới hạn (`skills/08-exec-review/references/fix-loop-limits.md`)?
- 5: mỗi bước có vào/ra rõ; điểm quyết định liệt kê lựa chọn; không có gì để ứng biến.
- 3: luồng chính rõ nhưng ≥1 bước dựa vào phán đoán không có tiêu chí, hoặc một nhánh biên bỏ ngỏ.
- 1: một danh sách chủ đề, không phải quy trình.

### 3. `guardrails` — Gate & xử lý thất bại (trọng số 3)
Gate (điều kiện đầu vào, status tài liệu), bảng red flag, luật cứng (agent KHÔNG BAO GIỜ được làm gì), lối thoát khi kẹt. Có chặn các lỗi quen thuộc của LLM cho việc này không: bịa nội dung/rule, bỏ qua verify, tuyên bố xong khi chưa có bằng chứng, tự chuyển status `ready`, sửa config linter để qua lint (Zero-Bypass), sửa mãi không dừng?
- 5: gate được ép, luật cứng tường minh, nhánh lỗi có chỉ dẫn, lối thoát trỏ đúng skill.
- 3: có gate nhưng ít nhất một lỗi quen thuộc chưa được chặn.
- 1: chỉ có happy path.

### 4. `economy` — Tiết kiệm ngữ cảnh (trọng số 2)
Progressive disclosure: SKILL.md gọn (< 500 dòng), chi tiết đẩy sang `references/` và chỉ đọc khi cần; không lặp nội dung đã có ở AGENTS.md hay skill khác; không có nội dung chết hoặc lỗi thời (đường dẫn cũ như `.claude/settings.json`, tên skill cũ).
- 5: SKILL.md chặt, references tách tốt, không có nội dung lỗi thời.
- 3: lặp đáng kể hoặc một mục lỗi thời, hoặc dài sát ngưỡng.
- 1: phình, trùng lặp, hoặc mâu thuẫn với trạng thái hiện tại của plugin.

### 5. `pipeline` — Khớp pipeline (trọng số 3)
Đọc/ghi đúng artifact (`docs/agentic-workflow/{specs,tech-designs,plans}/<doc-id>.md`, `features/**/*.feature`, sổ `$(git rev-parse --git-dir)/agentic-sdd/<doc-id>/`), tôn trọng doc-id và vòng đời status (draft → ready → completed, chỉ user chuyển), quy ước ID `BR-/NFR-/ADR-<SLUG>-NN`, bàn giao đúng cho skill kế, không lấn việc của skill khác (vd. chia task chỉ ở 05, ship chỉ ở 10, sửa code không ở 09).
- 5: hợp đồng artifact chính xác; bàn giao nêu tên skill; ranh giới với lân cận tường minh.
- 3: hợp đồng gần đúng nhưng ≥1 bàn giao mơ hồ hoặc một ranh giới bị rò.
- 1: mâu thuẫn hợp đồng pipeline ở đâu đó.
- Skill tiện ích không có artifact (vd. `receiving-code-review`): chấm mức nó ghép với skill gọi nó.

### 6. `actionability` — Cụ thể & ví dụ (trọng số 2)
Lệnh chính xác (kèm `--config` cho linter, cặp `.sh`/`.ps1` cho script), đường dẫn thật, ví dụ đúng/sai phủ các tình huống khác nhau, không có chỉ dẫn kiểu "xử lý phù hợp".
- 5: agent làm theo mọi chỉ dẫn mà không phải đoán; ví dụ phủ không gian quyết định.
- 3: phần lớn cụ thể; vài chỉ dẫn cần diễn giải.
- 1: lời khuyên trừu tượng.

## Tổng có trọng số

`total = (2*trigger + 3*workflow + 3*guardrails + 2*economy + 3*pipeline + 2*actionability) / 75 * 100`

## Mức độ finding (cho finding, không phải điểm)

- **critical** — làm agent hành xử sai hoặc gãy pipeline: lách được gate, mâu thuẫn giữa skill/AGENTS.md/hook, tham chiếu hỏng, chỉ dẫn đánh lừa agent.
- **major** — giảm đáng kể độ tin cậy: thiếu chặn một lỗi quen thuộc, chỉ dẫn mơ hồ ở điểm quyết định, chồng lấn trách nhiệm có thể định tuyến sai, nội dung lỗi thời gây hiểu sai.
- **minor** — trau chuốt: câu chữ, định dạng, lệch nhỏ không ảnh hưởng hành vi.

Báo **tối đa 6 finding quan trọng nhất** mỗi skill; chấm mức độ khắt khe (phần lớn là major/minor, critical hiếm).
