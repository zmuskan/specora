/**
 * Illustrations for phones with no photograph. They are original renders of six unbranded bodies
 * (see assets/source/render_devices.py). The body follows the model line, so a "Pro" looks like
 * the other "Pro" phones, but it says nothing about how the listed phone really looks.
 */
export type View = "back" | "front" | "edge" | "detail";

/** Every picture in public/devices has this size. */
export const DEVICE_SIZE = { width: 880, height: 1100 };

/** The same lists as BODIES in render_devices.py. A test checks that each file exists. */
export const BODIES: Record<string, [string, string, string]> = {
  lite: ["mist", "clay", "olive"],
  one: ["sand", "forest", "porcelain"],
  pro: ["graphite", "forest", "porcelain"],
  max: ["graphite", "sand", "mist"],
  trail: ["olive", "graphite", "clay"],
  air: ["porcelain", "sand", "mist"],
};
const KINDS = Object.keys(BODIES);

/** FNV-1a. The shift is the one that spreads the known brands most evenly over three finishes. */
function pick(text: string, choices: number): number {
  let mixed = 2166136261;
  for (const letter of text) mixed = Math.imul(mixed ^ letter.codePointAt(0)!, 16777619) >>> 0;
  return (mixed >>> 21) % choices;
}

/**
 * The picture for a phone. The same phone gets the same body and finish everywhere. Brands and
 * the 4G and 5G versions step through the finishes, so phones listed together tend to differ.
 */
export function devicePicture({ title }: { title: string }, view: View): string {
  const words = title.toLowerCase().split(/\s+/);
  const kind = KINDS.find((name) => words.includes(name)) ?? KINDS[pick(title, KINDS.length)]!;
  const step = pick(words[0] ?? "", 3) + KINDS.indexOf(kind) + (words.includes("5g") ? 1 : 0);
  return `/devices/${kind}-${BODIES[kind]![step % 3]}-${view}.webp`;
}
