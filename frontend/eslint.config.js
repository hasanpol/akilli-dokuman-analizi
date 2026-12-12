import tseslint from "typescript-eslint";
export default [
  { ignores: ["dist/**", "src/types/api.gen.ts", "src/components/liquid-glass/**"] },
  ...tseslint.configs.recommended,
];
