# Mẫu plan — `docs/agentic-workflow/plans/<doc-id>.md`

`check-plan-ownership` dựa vào hai quy ước: heading task là `### Task N: …`, và mỗi task có đúng một dòng `**Owns:** …`.

`````markdown
---
doc-id: yyyy-MM-dd-<feature-slug>   # trùng doc-id của spec
status: draft
---
# Plan: <Tên tính năng>

> Thực thi bằng `06b-subagent-driven-execution` (khuyên dùng từ 3 task) hoặc `06-exec-plan`. Các bước dùng checkbox `- [ ]` để theo dõi.

**Goal:** <một câu: plan này tạo ra gì>
**Architecture:** <2–3 câu về cách tiếp cận, tham chiếu ADR>
**Tech Stack:** <ngôn ngữ, framework, thư viện chính>

## Global Constraints
<Chép NGUYÊN VĂN từ spec/tech-design, mỗi dòng một ý. Implementer và reviewer của mọi task nhận mục này.>
- <giá trị chính xác, vd. "Tối đa 3 lần retry; lần thứ 4 trở đi không retry" (BR-<SLUG>-01)>
- <NFR, vd. "p95 < 300ms" (NFR-<SLUG>-01)>
- <version/thư viện/định dạng bắt buộc>

### Task 1: <Tên slice>
**Owns:** BR-<SLUG>-01, ADR-<SLUG>-01

**Files:**
- Create: `exact/path/to/file.go`
- Modify: `exact/path/to/existing.go:120-145`
- Test: `exact/path/to/file_test.go`

**Interfaces:**
- Consumes: <những gì task này dùng từ task trước — chữ ký chính xác; không có thì ghi "không có">
- Produces: <tên hàm, kiểu tham số và kiểu trả về mà task sau dựa vào>

- [ ] **Step 1: Viết test fail**
```go
func TestNextRetry(t *testing.T) {
    // BR-<SLUG>-01
    got, ok := NextRetry(4)
    if ok || got != 0 { t.Fatalf("attempt 4: got (%v,%v), want (0,false)", got, ok) }
}
```
- [ ] **Step 2: Chạy test, xác nhận FAIL**
Run: `go test ./internal/domain/ -run TestNextRetry`
Expected: FAIL — `undefined: NextRetry`
- [ ] **Step 3: Code tối thiểu**
```go
// BR-<SLUG>-01, ADR-<SLUG>-01
func NextRetry(attempt int) (time.Duration, bool) { … đầy đủ code … }
```
- [ ] **Step 4: Chạy test, xác nhận PASS**
Run: `go test ./internal/domain/ -run TestNextRetry`
Expected: PASS
- [ ] **Step 5: Commit**
```bash
git add internal/domain/retry.go internal/domain/retry_test.go
git commit -m "feat(order): add retry schedule"
```

### Task 2: [UI] <Tên slice có màn hình>
**Owns:** BR-<SLUG>-02
<… cùng cấu trúc; thêm dòng "Màn hình: <tên> (tech-design §7)" …>
`````
