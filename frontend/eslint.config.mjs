import next from "eslint-config-next/core-web-vitals";
import typescript from "eslint-config-next/typescript";

const config = [
  ...next,
  ...typescript,
  { ignores: [".next/**", "types/schema.d.ts", "next-env.d.ts", "playwright-report/**", "test-results/**"] },
  // Product images come from the owner's own hosts, which are not known at build time.
  { rules: { "@next/next/no-img-element": "off" } },
];

export default config;
