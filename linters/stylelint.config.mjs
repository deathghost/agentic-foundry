export default {
  extends: ["stylelint-config-standard", "stylelint-config-recommended-vue"],
  rules: {
    "declaration-no-important": true,
    "max-nesting-depth": 3,
    "selector-max-id": 0,
    "color-no-hex": [true, { message: "Dùng CSS Custom Properties (design tokens) thay vì hardcode mã màu hex." }],
    "declaration-property-value-disallowed-list": {
      "z-index": ["/^[0-9]{3,}$/"]
    }
  }
};
