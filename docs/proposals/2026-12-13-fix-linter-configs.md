# Đề xuất retro-to-lint: sửa `linters/.golangci.yml` và `linters/.sqlfluff`

- **Ngày:** 2026-12-13
- **Quy trình:** skill `11-retro-to-lint`, bước 3: trình bày diff cho Tech Lead phê duyệt trước khi áp dụng.
- **Trạng thái:** đã duyệt và áp dụng ngày 2026-12-20 (nội dung bên dưới mô tả config trước khi sửa)
- **Patch:** [`2026-12-13-fix-linter-configs.patch`](2026-12-13-fix-linter-configs.patch)

Hai file này nằm trong danh sách Zero-Bypass (AGENTS.md §5) và được hook `protect-linter-configs` bảo vệ, nên agent không tự sửa. Tech Lead cần tự áp dụng patch.

## Tóm tắt

Cả hai config đều có lỗi khiến một phần rule của plugin **không có tác dụng**, và linter **không báo gì** khi chạy. Vì vậy agent và CI vẫn thấy lint "sạch" trong khi code vi phạm rule.

| File | Lỗi | Hậu quả |
|---|---|---|
| `.golangci.yml` | Dùng khóa v1 `linters-settings:` trong config `version: "2"` | golangci-lint bỏ qua cả khối: `gocyclo` dùng ngưỡng mặc định 30 thay vì 15; hai rule `depguard` bị thay bằng list mặc định `Main` |
| `.golangci.yml` | `pkg: "$all/internal/..."` trong rule depguard | `$all` chỉ là biến cho `files`; trong `pkg` nó là chuỗi literal nên không bao giờ khớp |
| `.sqlfluff` | Section `[sqlfluff:capitalisation.*]` thiếu tiền tố `rules:` | Policy viết hoa keyword và viết thường định danh không được áp dụng; sqlfluff dùng policy mặc định `consistent` |

## Bằng chứng

Môi trường kiểm chứng: golangci-lint 2.16.0, depguard v2.3.0, sqlfluff 4.6.0. Mọi thử nghiệm chạy trong scratchpad, không sửa file gốc.

### 1. `linters-settings` bị bỏ qua

`golangci-lint config verify --config linters/.golangci.yml` trả exit 3:

```
jsonschema: "" does not validate with "/additionalProperties": additional properties 'linters-settings' not allowed
```

`golangci-lint run` thì **không** báo lỗi này. Thử trên một module probe có file `internal/domain/score.go` import `net/http`, import `internal/transport` cùng module, và một hàm có độ phức tạp vòng 17:

| Vi phạm | Config hiện tại | Config đề xuất |
|---|---|---|
| `config verify` | exit 3 | exit 0 |
| gocyclo 17 > 15 | không báo | báo |
| domain import `net/http` | không báo | báo (`domain-isolation`) |
| domain import `internal/transport` | báo nhưng sai lý do (list mặc định `Main`) | báo (`domain-isolation`) |
| service import `internal/transport` | không thử với config hiện tại | báo (`service-isolation`) |

List mặc định `Main` chỉ cho phép thư viện chuẩn trong mọi file. Nó bắt được gói `internal/transport` cùng module; theo mô tả list thì có lẽ nó cũng chặn mọi thư viện bên thứ ba (`github.com/...`) ở mọi gói, nhưng trường hợp này chưa được thử.

### 2. `$all` trong `pkg` không khớp

Theo mã nguồn depguard v2.3.0 (`internal/utils/variables.go`):

- `PathExpandable` (cho `files`) có `$all` và `$test`.
- `PackageExpandable` (cho `pkg`, `allow`, `deny`) chỉ có `$gostd`.

`pkg` được khớp theo tiền tố trên một prefix tree, không hỗ trợ wildcard. Khi đã chuyển sang `linters.settings` nhưng giữ nguyên `$all/internal/transport`, import domain → transport **vẫn không bị bắt**. Chỉ khi ghi đúng module path (`example.com/probe/internal/transport`), cả 4 vi phạm mới bị bắt.

### 3. Section `.sqlfluff` sai tên

| File SQL | Config hiện tại | Config đề xuất |
|---|---|---|
| Migration sai của fixture case 03 (keyword viết thường, `UPDATE` không `WHERE`) | exit 0, không lỗi | exit 1, 6 × CP01 |
| Migration đúng của fixture case 04 | exit 0 | exit 0 |
| `SELECT ID, NAME FROM ORDERS;` | 1 × LT09 | 3 × CP02 + 1 × LT09 |

## Thay đổi đề xuất

Xem diff đầy đủ trong file patch. Tóm tắt:

1. **`.golangci.yml`:**
   - Chuyển `linters-settings:` thành `linters.settings:`.
   - Thay `$all/internal/...` bằng `example.com/your-module/internal/...`.
   - Thêm comment **bắt buộc** thay giá trị này bằng module path trong `go.mod` khi chép config vào dự án.
2. **`.sqlfluff`:** đổi `[sqlfluff:capitalisation.keywords]` và `[sqlfluff:capitalisation.identifiers]` thành `[sqlfluff:rules:capitalisation.*]`.

Áp dụng (Tech Lead, tại root repo plugin):

```powershell
git apply docs/proposals/2026-12-13-fix-linter-configs.patch
```

Kiểm tra sau khi áp dụng:

```powershell
golangci-lint config verify --config linters/.golangci.yml
```

## Điểm cần Tech Lead quyết

1. **Module path giả `example.com/your-module`.** depguard không cho phép wildcard trong `pkg`, nên plugin không thể viết rule dùng chung cho mọi dự án. Nếu dự án quên thay giá trị này, hai rule cấm import `transport`/`repository` lại âm thầm không có tác dụng. Hai cách giảm rủi ro:
   - **Đã làm:** README §3 có thêm mục "Dự án Go: thay module path trong `.golangci.yml` (bắt buộc)". Mục này có lệnh thay cho bash và PowerShell, cùng lệnh kiểm tra. Cả hai lệnh đã được thử trên module probe: kết quả giống nhau, không ghi BOM, `config verify` exit 0, bắt đủ 4 vi phạm.
   - **Đã làm:** `scripts/check-golangci-config.sh` / `.ps1`. Script báo lỗi (exit 1) khi:
     - config còn module path giả;
     - `pkg` của depguard dùng biến khác `$gostd`;
     - config v2 còn khóa `linters-settings:`;
     - `golangci-lint config verify` fail.

     Script bỏ qua (exit 0) khi không có `go.mod`. README §3 và skill `09-verify-done` gọi script này. Trên config hiện tại, script báo 3 lỗi: `$all`, `linters-settings` và schema. Trên config đề xuất, script báo lỗi khi chưa thay module path và exit 0 khi đã thay. Comment trong patch không chứa chuỗi module path giả, để lệnh thay trong README không sửa nhầm comment.
2. **Lint sẽ chặt hơn sau khi áp dụng.**
   - `gocyclo` dùng ngưỡng 15 thay vì 30.
   - Keyword SQL phải viết hoa, định danh phải viết thường.

   Code hiện có trong các dự án dùng plugin có thể bắt đầu báo lỗi. Đây là hành vi đúng theo ý định ban đầu của config, nhưng nên báo trước cho các team.
3. **Ngoài phạm vi patch:** sqlfluff không có rule nào bắt `UPDATE`/`DELETE` thiếu `WHERE`. Lỗi này hiện chỉ được phát hiện qua review (`sql-reviewer`, `08-exec-review`).
