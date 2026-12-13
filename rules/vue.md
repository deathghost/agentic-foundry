---
paths: ["**/*.vue"]
---
# Vue 3 Architecture, Patterns & Conventions

## 1. Architecture & Design Patterns
- **Composition API (`<script setup lang="ts">`):** Chuẩn hóa thứ tự khai báo: `defineProps` / `defineEmits` -> composables/stores -> reactive state (`ref`) -> `computed` -> `watch` / lifecycle -> event handlers/methods.
- **Smart vs Dumb Components:** Tách Page/Container components (gọi Pinia store, API) khỏi Presentational components (chỉ nhận `defineProps` và phát `defineEmits`).
- **Composables (`use*.ts`):** Gom logic tái sử dụng vào `composables/`, luôn dọn dẹp listener/timer trong `onUnmounted`.

## 2. Conventions & Best Practices
- Dùng type-based `defineProps<{ ... }>()` và `defineEmits<{ ... }>()`.
- Dùng `computed()` cho giá trị phái sinh thay vì cập nhật thủ công qua `watch`.
- Dùng `storeToRefs()` khi destructure state/getters từ Pinia store.

## 3. Anti-patterns Cấm
- Trộn lẫn Options API (`data`, `methods`) với Composition API.
- Mutate trực tiếp prop từ component cha.
- Dùng `v-if` chung phần tử với `v-for`, hoặc dùng `index` làm `:key` cho danh sách động.
