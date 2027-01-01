type Spec = { key: string };

const GROUPS = [
  { title: "Price and stock", keys: ["price", "availability"] },
  { title: "Display", keys: ["display_size", "refresh_rate"] },
  { title: "Performance", keys: ["processor", "processor_tier", "ram_gb", "storage_gb", "operating_system"] },
  { title: "Camera", keys: ["main_camera_mp"] },
  { title: "Battery", keys: ["battery_mah", "wireless_charging"] },
  { title: "Connectivity", keys: ["supports_5g", "supports_nfc", "dual_sim"] },
  { title: "Physical design", keys: ["weight_g", "water_resistance"] },
  { title: "Service", keys: ["warranty_months", "delivery_days"] },
];
const PLACED = new Set(GROUPS.flatMap((group) => group.keys));

/** What a number doesn't tell you, said next to the number. */
export const CAVEATS: Record<string, string> = {
  battery_mah: "Capacity, not running time",
  main_camera_mp: "Resolution, not photo quality",
};

/** The same order and headings on product and comparison pages. A value the site doesn't know goes last. */
export function groupSpecs<T extends Spec>(specs: T[]): { title: string; specs: T[] }[] {
  return [
    ...GROUPS.map((group) => ({ title: group.title, specs: group.keys.flatMap((key) => specs.filter((spec) => spec.key === key)) })),
    { title: "Other details", specs: specs.filter((spec) => !PLACED.has(spec.key)) },
  ].filter((group) => group.specs.length > 0);
}
