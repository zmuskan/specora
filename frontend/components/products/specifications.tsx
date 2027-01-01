import type { ProductDetail } from "@/types/api";

const GROUPS = [
  { title: "Performance", keys: ["processor", "processor_tier", "ram_gb", "storage_gb", "operating_system"] },
  { title: "Display and camera", keys: ["display_size", "refresh_rate", "main_camera_mp"] },
  { title: "Battery", keys: ["battery_mah", "wireless_charging"] },
  { title: "Connections", keys: ["supports_5g", "supports_nfc", "dual_sim"] },
  { title: "Build", keys: ["weight_g", "water_resistance"] },
  { title: "Buying", keys: ["availability", "warranty_months", "delivery_days"] },
];
const PLACED = new Set(GROUPS.flatMap((group) => group.keys));

export function Specifications({ product }: { product: ProductDetail }) {
  const groups = [
    ...GROUPS.map((group) => ({
      title: group.title,
      specs: product.specifications.filter((spec) => group.keys.includes(spec.key)),
    })),
    {
      title: "Other details",
      specs: [
        ...product.specifications.filter((spec) => !PLACED.has(spec.key)),
        ...Object.entries(product.other_attributes).map(([label, value]) => ({ key: label, label, value, listed: true })),
      ],
    },
  ].filter((group) => group.specs.length > 0);
  return (
    <section aria-label="Specifications">
      <h2 className="text-2xl font-bold">Specifications</h2>
      <table className="w-full border-collapse text-left">
        {groups.map((group) => (
          <tbody key={group.title}>
            <tr><th scope="rowgroup" colSpan={2} className="pb-2 pt-5 text-sm font-bold">{group.title}</th></tr>
            {group.specs.map((spec) => (
              <tr key={spec.key} className="border-b border-line bg-card">
                <th scope="row" className="w-1/2 px-3 py-2.5 font-normal text-muted sm:px-4">{spec.label}</th>
                <td className={`px-3 py-2.5 sm:px-4 ${spec.listed ? "font-semibold tabular-nums" : "text-muted"}`}>{spec.value}</td>
              </tr>
            ))}
          </tbody>
        ))}
      </table>
      <p className="mt-3 text-sm text-muted">
        From catalogue record {product.source_record} ({product.source}). “Not listed” means the record has no value.
        Megapixels don&rsquo;t show photo quality, and battery capacity isn&rsquo;t running time.
      </p>
    </section>
  );
}

/** Counts worked out by the API from listed values. */
export function Standing({ product }: { product: ProductDetail }) {
  const sides = [
    { title: "Ahead on", items: product.strengths, empty: "No listed value stands out." },
    { title: "Worth checking", items: product.considerations, empty: "Nothing trails most phones here." },
  ];
  return (
    <section aria-label="How it compares here" className="mb-10">
      <h2 className="text-2xl font-bold">How it compares here</h2>
      <div className="mt-3 grid gap-px border border-line bg-line sm:grid-cols-2">
        {sides.map((side) => (
          <div key={side.title} className="bg-card p-4 sm:p-5">
            <h3 className="font-bold">{side.title}</h3>
            {side.items.length > 0 ? (
              <ul className="mt-2 space-y-1.5">{side.items.map((item) => <li key={item}>{item}</li>)}</ul>
            ) : (
              <p className="mt-2 text-muted">{side.empty}</p>
            )}
          </div>
        ))}
      </div>
      <p className="mt-2 text-sm text-muted">Counts of phones that list each value. This is not a review.</p>
    </section>
  );
}
