"use client";

import { useRouter } from "next/navigation";
import { startTransition, useOptimistic, useState, type FormEvent, type ReactNode } from "react";

import { searchHref, withConstraint } from "@/lib/search-state";
import type { FilterOptions, ShoppingState } from "@/types/api";

function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="border-t border-line py-4 first:border-t-0 first:pt-0">
      <legend className="float-left mb-2 w-full text-sm font-bold">{title}</legend>
      <div className="clear-both">{children}</div>
    </fieldset>
  );
}

type Flag = "supports_5g" | "supports_nfc" | "wireless_charging" | "in_stock";
const FLAGS: { key: Flag; label: string }[] = [
  { key: "in_stock", label: "In stock" },
  { key: "supports_5g", label: "5G" },
  { key: "supports_nfc", label: "NFC" },
  { key: "wireless_charging", label: "Wireless charging" },
];

const numberOrNull = (value: FormDataEntryValue | null) => {
  const number = Number(value);
  return value && Number.isInteger(number) && number > 0 ? number : null;
};

export function FilterPanel({ state: loaded, options }: { state: ShoppingState; options: FilterOptions }) {
  const router = useRouter();
  // Show a change at once, and build the next one on it, without waiting for the results.
  const [state, setState] = useOptimistic(loaded);
  const { constraints } = state;
  const go = (next: ShoppingState) =>
    startTransition(() => {
      setState(next);
      router.push(searchHref(next), { scroll: false });
    });

  function setPrice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const min = numberOrNull(form.get("min_price"));
    const max = numberOrNull(form.get("max_price"));
    go(withConstraint(withConstraint(state, "min_price", min), "max_price", max));
  }

  function toggleBrand(name: string) {
    const chosen = constraints.brands_include;
    const same = (brand: string) => brand.toLowerCase() === name.toLowerCase();
    go(withConstraint(state, "brands_include", chosen.some(same) ? chosen.filter((b) => !same(b)) : [...chosen, name]));
  }

  const minimum = (key: "min_ram_gb" | "min_storage_gb", label: string, values: number[]) => (
    <label className="block text-sm">
      <span className="mb-1 block font-bold">{label}</span>
      <select
        className="field"
        value={constraints[key] ?? ""}
        onChange={(event) => go(withConstraint(state, key, numberOrNull(event.target.value)))}
      >
        <option value="">Any</option>
        {[...new Set([...values, ...(constraints[key] ? [constraints[key]] : [])])].sort((a, b) => a - b).map((value) => (
          <option key={value} value={value}>{value} GB or more</option>
        ))}
      </select>
    </label>
  );

  return (
    <div>
      <Group title="Price">
        <form onSubmit={setPrice} key={`${constraints.min_price}-${constraints.max_price}`} className="grid grid-cols-2 gap-2">
          <label className="text-sm"><span className="mb-1 block text-muted">From ₹</span>
            <input name="min_price" type="number" inputMode="numeric" min={1} max={10000000} defaultValue={constraints.min_price ?? ""} placeholder={options.price_min ? String(Math.floor(options.price_min)) : ""} className="field" />
          </label>
          <label className="text-sm"><span className="mb-1 block text-muted">To ₹</span>
            <input name="max_price" type="number" inputMode="numeric" min={1} max={10000000} defaultValue={constraints.max_price ?? ""} placeholder={options.price_max ? String(Math.ceil(options.price_max)) : ""} className="field" />
          </label>
          <button type="submit" className="button-quiet col-span-2">Set price</button>
        </form>
      </Group>
      <Group title="Must have">
        {FLAGS.map(({ key, label }) => (
          <label key={key} className="flex min-h-10 items-center gap-3 text-sm">
            <input
              type="checkbox" className="size-5 accent-brand" checked={constraints[key] === true}
              onChange={(event) => go(withConstraint(state, key, event.target.checked ? true : null))}
            />
            {label}
          </label>
        ))}
      </Group>
      <div className="space-y-4 border-t border-line py-4">
        {minimum("min_ram_gb", "RAM", options.ram_gb)}
        {minimum("min_storage_gb", "Storage", options.storage_gb)}
        <label className="block text-sm">
          <span className="mb-1 block font-bold">Water resistance</span>
          <select
            className="field" value={constraints.water_resistance ?? ""}
            onChange={(event) => go(withConstraint(state, "water_resistance", event.target.value || null))}
          >
            <option value="">Any</option>
            {[...new Set([...options.water_ratings, ...(constraints.water_resistance ? [constraints.water_resistance] : [])])].map((rating) => (
              <option key={rating} value={rating}>{rating} or better</option>
            ))}
          </select>
        </label>
      </div>
      <Group title="Brand">
        {options.brands.map((brand) => (
          <label key={brand.name} className="flex min-h-10 items-center gap-3 text-sm">
            <input
              type="checkbox" className="size-5 accent-brand"
              checked={constraints.brands_include.some((b) => b.toLowerCase() === brand.name.toLowerCase())}
              onChange={() => toggleBrand(brand.name)}
            />
            <span className="flex-1">{brand.name}</span>
            <span className="tabular-nums text-muted">{brand.count}</span>
          </label>
        ))}
      </Group>
    </div>
  );
}

/** Always open beside the results on wide screens, folded above them on small ones. */
export function Filters({ count, ...props }: { state: ShoppingState; options: FilterOptions; count: number }) {
  const [open, setOpen] = useState(false);
  return (
    <section aria-label="Filters" className="lg:w-60 lg:shrink-0">
      <button type="button" aria-expanded={open} aria-controls="filter-panel" onClick={() => setOpen(!open)} className="button-quiet w-full lg:hidden">
        {open ? "Hide filters" : `Filters${count ? ` (${count})` : ""}`}
      </button>
      <div id="filter-panel" className={`${open ? "mt-3 block border border-line bg-card p-4" : "hidden"} lg:mt-0 lg:block lg:border-0 lg:bg-transparent lg:p-0`}>
        <FilterPanel {...props} />
      </div>
    </section>
  );
}
