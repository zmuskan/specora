import { existsSync } from "node:fs";

import { describe, expect, it } from "vitest";

import { BODIES, devicePicture, type View } from "@/lib/devices";

const phones = ["Alder", "Birch", "Cedar", "Maple", "Rowan"].flatMap((brand) =>
  ["Lite", "One", "Pro", "Max", "Trail", "Air"].flatMap((line) => ["4G", "5G"].map((network) => ({ title: `${brand} ${line} ${network}` }))));

describe("phone illustrations", () => {
  it("has a file for every body, finish and view", () => {
    for (const [body, finishes] of Object.entries(BODIES))
      for (const finish of finishes)
        for (const view of ["back", "front", "edge", "detail"]) expect(existsSync(`public/devices/${body}-${finish}-${view}.webp`), `${body}-${finish}-${view}`).toBe(true);
  });

  it("gives a line its own body and a pair of versions different finishes", () => {
    for (const phone of phones) expect(devicePicture(phone, "back")).toContain(`/${phone.title.split(" ")[1]!.toLowerCase()}-`);
    for (let index = 0; index < phones.length; index += 2) expect(devicePicture(phones[index]!, "back")).not.toBe(devicePicture(phones[index + 1]!, "back"));
  });

  it("shows another side of the same phone, and copes with a name it does not know", () => {
    const views: View[] = ["back", "front", "edge", "detail"];
    const files = views.map((view) => devicePicture({ title: "Aster Nine" }, view));
    expect(new Set(files).size).toBe(4);
    expect(new Set(files.map((file) => file.replace(/-[a-z]+\.webp$/, ""))).size).toBe(1);
  });
});
