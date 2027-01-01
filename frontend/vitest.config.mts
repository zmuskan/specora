import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

/** Gives imported pictures the shape Next.js gives them. */
const pictures = {
  name: "pictures",
  enforce: "pre" as const,
  load(id: string) {
    if (!id.endsWith(".webp")) return null;
    return `export default ${JSON.stringify({ src: `/${id.split("/").pop()}`, width: 960, height: 1200 })}`;
  },
};

export default defineConfig({
  plugins: [pictures, react()],
  resolve: { alias: { "@": import.meta.dirname } },
  test: { environment: "jsdom", setupFiles: ["./tests/setup.ts"], include: ["tests/**/*.test.{ts,tsx}"] },
});
