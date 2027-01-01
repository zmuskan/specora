import { expect, it } from "vitest";

import { brandKey, brandStyles, modelName } from "@/lib/brand";

it("drops a repeated brand but never the whole name", () => {
  expect(modelName("Cedar Lite 5G", "Cedar")).toBe("Lite 5G");
  expect(modelName("Cedarwood 5G", "Cedar")).toBe("Cedarwood 5G");
  expect(modelName("Cedar", "Cedar")).toBe("Cedar");
});

it("gives neighbouring brands different tones and cannot be used to inject CSS", () => {
  expect(brandKey("Cedar")).toBe(brandKey("CEDAR"));
  const tones = brandStyles(["Alder", "Birch", "Cedar", "Maple", "Rowan"]).match(/#\w{6}/g)!;
  expect(new Set(tones).size).toBe(5);
  expect(brandStyles(['x"]{}</style><script>'])).toMatch(/^\[data-brand="\w+"\]\{background-color:#\w{6}\}$/);
});
