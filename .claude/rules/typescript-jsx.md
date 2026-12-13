---
paths: ["**/*.ts", "**/*.tsx", "**/*.jsx"]
---
# TypeScript & JSX Architecture, Patterns & Conventions

## 1. Architecture & Design Patterns
- **Feature-Sliced / Domain Modules:** Gom code theo tính năng (`features/<domain>/`: components, hooks, api, types, tests) thay vì chia rải rác theo loại file kỹ thuật.
- **Type-Driven State Modeling:** Dùng **Discriminated Unions** (`{ status: 'loading' } | { status: 'success'; data: T } | { status: 'error'; error: AppError }`) thay vì nhiều cờ boolean rời rạc (`isLoading`, `isError`).
- **Component & Hook Composition:** Tách logic phức tạp ra custom hooks; ưu tiên Composition (`children`, render props) thay vì prop drilling > 2 cấp.

## 2. Conventions & Best Practices
- Bật `strict: true` và `noUncheckedIndexedAccess: true`.
- Validate mọi payload từ bên ngoài (API response, form, URL params) bằng schema validator (`zod` / `valibot`) tại boundary.
- Luôn xử lý Promise (`await` hoặc `.catch`), không để floating promises.

## 3. Anti-patterns Cấm
- Dùng `any`, `@ts-ignore`, hoặc ép kiểu mù `as Type` không qua type guard.
- Dùng `useEffect` để tính derived state hoặc đồng bộ state vòng lặp.
- Mutate trực tiếp state hoặc props.
