---
paths: ["**/*.java", "pom.xml", "build.gradle", "build.gradle.kts"]
---
# Java Architecture, Patterns & Conventions

## 1. Architecture & Design Patterns
- **Hexagonal / Layered Architecture:** `web/controller` (DTO & validation) -> `service/application` (`@Transactional` boundary) -> `domain` (Rich Domain Model, invariants) -> `persistence/infrastructure`.
- **Rich Domain over Anemic Model:** Đưa logic chuyển trạng thái và kiểm tra bất biến vào bên trong Domain Entity/Aggregate thay vì dồn toàn bộ vào Service.
- **Modern Java (17/21+):** Dùng `record` cho DTO/Value Object bất biến; dùng `sealed interface` + pattern matching cho state machine/kết quả hữu hạn; bắt buộc **Constructor Injection** (`final` fields), cấm Field Injection (`@Autowired` trên field).

## 2. Conventions & Best Practices
- Không trả về `null` cho collection hoặc kết quả có thể rỗng; dùng `List.of()` hoặc `Optional<T>` làm return type (không dùng `Optional` làm parameter hoặc field).
- Tách biệt JPA `@Entity` khỏi API Request/Response DTO.
- Dùng `@Transactional(readOnly = true)` cho các query chỉ đọc.

## 3. Anti-patterns Cấm
- Nuốt exception (`catch (Exception e) {}` hoặc `e.printStackTrace()`).
- Self-invocation method `@Transactional` trong cùng một class (`this.save(...)` làm mất Spring proxy).
- Truy vấn DB bên trong vòng lặp gây lỗi N+1.
