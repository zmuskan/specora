type Spec = { key: string };

/** Phone fields come first in each list, then the facts other categories use. */
const GROUPS = [
  { title: "Price and stock", keys: ["price", "availability"] },
  { title: "Display", keys: ["display_size", "refresh_rate", "screen_size_in", "resolution"] },
  { title: "Performance", keys: ["processor", "processor_tier", "ram_gb", "storage_gb", "operating_system", "power_w", "capacity_l", "max_load_kg"] },
  { title: "Light", keys: ["lumens", "colour_temperature_k", "dimmable", "bulb_included"] },
  { title: "Camera", keys: ["main_camera_mp"] },
  { title: "Battery", keys: ["battery_mah", "wireless_charging", "battery_hours", "battery_capacity_mah", "rechargeable"] },
  { title: "Connections", keys: ["supports_5g", "supports_nfc", "dual_sim", "wireless", "bluetooth", "bluetooth_version", "wifi", "voice_assistant", "usb_c", "cable_length_m"] },
  { title: "Features", keys: ["noise_cancelling", "microphone", "fit", "compatible_with", "case_type", "bed_size", "thread_count", "induction", "dishwasher_safe", "water_resistant", "paper_size", "piece_count", "pack_count"] },
  { title: "Size and material", keys: ["width_cm", "depth_cm", "height_cm", "weight_g", "weight_kg", "material", "colour", "finish", "water_resistance", "listed_size"] },
  { title: "Service", keys: ["warranty_months", "delivery_days"] },
  { title: "Record", keys: ["condition", "model_number", "model_year"] },
];
const PLACED = new Set(GROUPS.flatMap((group) => group.keys));

/** What a number doesn't tell you, said next to the number. */
export const CAVEATS: Record<string, string> = {
  battery_mah: "Capacity, not running time",
  battery_capacity_mah: "Capacity, not running time",
  battery_hours: "As the maker stated it, not measured",
  main_camera_mp: "Resolution, not photo quality",
  thread_count: "Makers count threads in different ways",
  listed_size: "From the record, which sometimes describes the box",
};

/** The same order and headings on product and comparison pages. A value the site doesn't know goes last. */
export function groupSpecs<T extends Spec>(specs: T[]): { title: string; specs: T[] }[] {
  return [
    ...GROUPS.map((group) => ({ title: group.title, specs: group.keys.flatMap((key) => specs.filter((spec) => spec.key === key)) })),
    { title: "Other details", specs: specs.filter((spec) => !PLACED.has(spec.key)) },
  ].filter((group) => group.specs.length > 0);
}
