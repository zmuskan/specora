import { existsSync } from "node:fs";
import { describe, expect, it } from "vitest";

import { along, faded, framesAt, HOME, LAST, moveFile, settle, type Shape, STEPS, tiltFile, TILTS, travelled } from "@/lib/camera-path";

describe("the camera's path", () => {
  it("goes out to the last stop and back to the whole chair", () => {
    expect([0, 1, LAST, HOME - 0.5, HOME].map(along)).toEqual([0, 1, 3, 1.5, 0]);
  });

  it("fades the lettering before the chair moves", () => {
    expect(travelled(0.1)).toBe(0);
    expect(faded(0.1)).toBeLessThan(1);
    expect(faded(0.3)).toBe(1);
    expect(travelled(0.3)).toBeGreaterThan(0);
    expect([1, 2, 3].map(travelled)).toEqual([1, 2, 3]);
  });

  it("shows a stop exactly as it was rendered", () => {
    for (const shape of ["wide", "tall"] as Shape[]) {
      for (let stop = 0; stop <= LAST; stop += 1) {
        const [only, ...rest] = framesAt(shape, stop);
        expect(rest).toEqual([]);
        expect(only).toMatchObject({ frame: stop * STEPS, scale: 1, opacity: 1 });
        expect(Math.abs(only!.x) + Math.abs(only!.y)).toBeCloseTo(0);
      }
    }
  });

  it("only ever moves closer on the way out, without a jump", () => {
    let before = 0;
    for (let at = 0; at < LAST; at += 0.02) {
      const [first] = framesAt("wide", at);
      // The first frame is enlarged until the next one takes over.
      expect(first!.scale).toBeGreaterThanOrEqual(1);
      expect(first!.scale).toBeLessThan(1.35);
      expect(first!.frame).toBeGreaterThanOrEqual(before);
      before = first!.frame;
    }
  });

  it("has a picture for every frame", () => {
    for (const shape of ["wide", "tall"] as Shape[]) {
      for (let frame = 0; frame <= LAST * STEPS; frame += 1) expect(existsSync(`public${moveFile(shape, frame)}`)).toBe(true);
    }
    for (let frame = 0; frame < TILTS; frame += 1) expect(existsSync(`public${tiltFile(frame)}`)).toBe(true);
  });
});

describe("letting go of a drag", () => {
  it("settles on the nearest stop", () => {
    expect(settle(1.6, 0, 1)).toBe(2);
    expect(settle(1.3, 0, 1)).toBe(1);
  });
  it("takes a quick flick as one step", () => {
    expect(settle(1.2, 0.003, 1)).toBe(2);
    expect(settle(0.9, -0.003, 1)).toBe(0);
  });
  it("stays within the tour", () => {
    expect(settle(0, -0.01, 0)).toBe(0);
    expect(settle(3.9, 0.01, 4)).toBe(HOME);
  });
});
