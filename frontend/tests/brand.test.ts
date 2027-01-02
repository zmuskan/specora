import { expect, it } from "vitest";

import { modelName } from "@/lib/brand";

it("drops a repeated brand but never the whole name", () => {
  expect(modelName("Cedar Lite 5G", "Cedar")).toBe("Lite 5G");
  expect(modelName("Cedarwood 5G", "Cedar")).toBe("Cedarwood 5G");
  expect(modelName("Cedar", "Cedar")).toBe("Cedar");
});
