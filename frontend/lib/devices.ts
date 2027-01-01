/**
 * Illustrations for phones with no photograph. They are original renders of an unbranded phone
 * (see assets/source/render_devices.py), so they say nothing about a listed phone's design.
 */
import type { StaticImageData } from "next/image";

import forestBack from "@/assets/devices/forest-back.webp";
import forestDetail from "@/assets/devices/forest-detail.webp";
import forestEdge from "@/assets/devices/forest-edge.webp";
import forestFront from "@/assets/devices/forest-front.webp";
import graphiteBack from "@/assets/devices/graphite-back.webp";
import graphiteDetail from "@/assets/devices/graphite-detail.webp";
import graphiteEdge from "@/assets/devices/graphite-edge.webp";
import graphiteFront from "@/assets/devices/graphite-front.webp";
import mistBack from "@/assets/devices/mist-back.webp";
import mistDetail from "@/assets/devices/mist-detail.webp";
import mistEdge from "@/assets/devices/mist-edge.webp";
import mistFront from "@/assets/devices/mist-front.webp";
import oliveBack from "@/assets/devices/olive-back.webp";
import oliveDetail from "@/assets/devices/olive-detail.webp";
import oliveEdge from "@/assets/devices/olive-edge.webp";
import oliveFront from "@/assets/devices/olive-front.webp";
import porcelainBack from "@/assets/devices/porcelain-back.webp";
import porcelainDetail from "@/assets/devices/porcelain-detail.webp";
import porcelainEdge from "@/assets/devices/porcelain-edge.webp";
import porcelainFront from "@/assets/devices/porcelain-front.webp";
import sandBack from "@/assets/devices/sand-back.webp";
import sandDetail from "@/assets/devices/sand-detail.webp";
import sandEdge from "@/assets/devices/sand-edge.webp";
import sandFront from "@/assets/devices/sand-front.webp";

export type View = "back" | "front" | "edge" | "detail";
type Device = Record<View, StaticImageData>;

// In this order, phones listed next to each other get clearly different finishes.
const DEVICES: Device[] = [
  { back: forestBack, front: forestFront, edge: forestEdge, detail: forestDetail },
  { back: porcelainBack, front: porcelainFront, edge: porcelainEdge, detail: porcelainDetail },
  { back: graphiteBack, front: graphiteFront, edge: graphiteEdge, detail: graphiteDetail },
  { back: sandBack, front: sandFront, edge: sandEdge, detail: sandDetail },
  { back: mistBack, front: mistFront, edge: mistEdge, detail: mistDetail },
  { back: oliveBack, front: oliveFront, edge: oliveEdge, detail: oliveDetail },
];

/** The same phone gets the same finish everywhere. */
export function deviceFor(id: string): Device {
  let mixed = 2166136261;
  for (const letter of id) mixed = Math.imul(mixed ^ letter.codePointAt(0)!, 16777619) >>> 0;
  // The low digits of this hash follow the last letters of the id too closely, so use higher ones.
  return DEVICES[(mixed >>> 11) % DEVICES.length]!;
}
