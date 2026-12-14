# Gherkin rules — chi tiết 8 tiêu chí

Ví dụ dùng tính năng giả định "điều chỉnh hóa đơn" (`<SLUG>` = `INVOICE-ADJUST`).

## Mẫu file chuẩn

```gherkin
@story-1234
Feature: Điều chỉnh hóa đơn đã phát hành
  Để sổ sách khớp với giao dịch thực tế,
  kế toán cần điều chỉnh hóa đơn đã phát hành bằng hóa đơn điều chỉnh.

  # ADR-INVOICE-ADJUST-01: hóa đơn điều chỉnh là bản ghi mới, không sửa bản gốc
  @BR-INVOICE-ADJUST-01
  Rule: Hóa đơn đã phát hành không được sửa trực tiếp

    @api
    Scenario: Điều chỉnh hóa đơn đã phát hành tạo hóa đơn điều chỉnh mới
      Given một hóa đơn đã phát hành
      When kế toán điều chỉnh số tiền của hóa đơn đó
      Then hệ thống lập một hóa đơn điều chỉnh tham chiếu hóa đơn gốc
      And hóa đơn gốc giữ nguyên

    @api
    Scenario: Không thể sửa trực tiếp hóa đơn đã phát hành
      Given một hóa đơn đã phát hành
      When kế toán sửa trực tiếp số tiền của hóa đơn đó
      Then yêu cầu bị từ chối vì hóa đơn đã phát hành
```

## 1. Bám đúng rule
Mỗi scenario chỉ minh họa rule chứa nó. Scenario kiểm thêm một rule khác → tách sang Rule đó.

## 2. Declarative, không imperative
| Sai (imperative) | Đúng (declarative) |
|---|---|
| Given tôi mở trang hóa đơn / And tôi chọn hóa đơn số 123 / And tôi bấm "Điều chỉnh" | Given một hóa đơn đã phát hành |
| When tôi nhập 500000 vào ô số tiền và bấm Lưu | When kế toán điều chỉnh số tiền của hóa đơn đó |

## 3. Một cặp When → Then chính; dữ liệu có chủ đích
- Một hành động chính, một nhóm kết quả. Hai hành động nối tiếp → hai scenario.
- Giữ dữ liệu minh họa rule: "quá hạn 31 ngày", "lần retry thứ 4". Bỏ dữ liệu tùy tiện: "khách hàng Nguyễn Văn A, mã KH0001" → "một khách hàng".
- Không đưa kiểm thử kỹ thuật (null, chuỗi rỗng, ký tự đặc biệt, mã HTTP) vào living docs; chúng thuộc unit test.

## 4. Mọi scenario nằm trong một Rule
`Rule:` gom các scenario của cùng một BR và mang tag `@BR`. Scenario ngoài Rule không truy vết được.

## 5. Scenario Outline có điều kiện
Dùng khi luồng giống hệt và chỉ dữ liệu đổi, để làm rõ một chính sách:
```gherkin
  @BR-INVOICE-ADJUST-02
  Rule: Thuế suất theo loại hàng

    @api
    Scenario Outline: Thuế suất áp theo loại hàng
      Given một hóa đơn bán <loại hàng>
      When hóa đơn được phát hành
      Then thuế suất áp dụng là <thuế suất>

      Examples:
        | loại hàng  | thuế suất |
        | hàng thiết yếu | 5%    |
        | hàng thông thường | 10% |
```
Không dùng Outline để gộp thành công và thất bại, hoặc để đổi hành động theo biến.

## 6. Không phụ thuộc UI
Không có "nút", "màn hình", "popup", "trường", "disabled". Trạng thái nghiệp vụ ("đã phát hành", "bị khóa") được phép.

## 7. Ngôn ngữ
Keyword tiếng Anh, step tiếng Việt có dấu, câu ngắn, chủ ngữ là vai trò nghiệp vụ ("kế toán", "hệ thống").

## 8. Đúng và đủ
Mỗi ví dụ ✅/❌ của BR có ít nhất một scenario. Không thêm scenario chỉ để tăng số lượng; mỗi scenario phải nói điều mà scenario khác chưa nói.

## Lỗi thường gặp
| Lỗi | Sửa |
|---|---|
| `@ADR-…` làm tag | Chuyển thành comment `# ADR-…` |
| Một Rule gắn 2 BR | Tách thành 2 Rule |
| Scenario không có `@api/@web/@integration` | Thêm tag loại test |
| BR trong `.feature` không có trong spec | Bỏ, hoặc bổ sung spec qua 02 (không tự tạo ID) |
