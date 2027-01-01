"use client";

import { useRouter } from "next/navigation";
import { startTransition, useOptimistic, useState, type FormEvent, type ReactNode } from "react";

import { Drawer } from "@/components/common/drawer";
import { ChevronIcon } from "@/components/common/icons";
import { EMPTY_STATE, searchHref, withConstraint } from "@/lib/search-state";
import type { FilterOptions, ShoppingState } from "@/types/api";

function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="border-t border-hairline py-6 first:border-t-0 first:pt-0">
      <legend className="float-left mb-3 w-full text-sm font-semibold">{title}</legend>
      <div className="clear-both">{children}</div>
    </fieldset>
  );
}

/** A native select with the site's own arrow. */
function Choice({ label, value, onChange, children }: { label: string; value: string | number; onChange: (value: string) => void; children: ReactNode }) {
  return (
    <label className="relative block">
      <span className="mb-2 block text-sm font-semibold">{label}</span>
      <select className="field appearance-none pr-9" value={value} onChange={(event) => onChange(event.target.value)}>{children}</select>
      <ChevronIcon className="pointer-events-none absolute bottom-3.5 right-3 size-4" />
    </label>
  );
}

const CHECK_ROW = "flex min-h-10 items-center gap-3 text-sm transition-colors hover:text-forest has-checked:font-medium has-checked:text-forest";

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

export function FilterPanel({ state: loaded, options, asked }: { state: ShoppingState; options: FilterOptions; asked?: string | null }) {
  const router = useRouter();
  // Show a change at once, and build the next one on it, without waiting for the results.
  const [state, setState] = useOptimistic(loaded);
  const { constraints } = state;
  const go = (next: ShoppingState) =>
    startTransition(() => {
      setState(next);
      router.push(searchHref(next, asked), { scroll: false });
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
    <Choice label={label} value={constraints[key] ?? ""} onChange={(value) => go(withConstraint(state, key, numberOrNull(value)))}>
      <option value="">Any</option>
      {[...new Set([...values, ...(constraints[key] ? [constraints[key]] : [])])].sort((a, b) => a - b).map((value) => (
        <option key={value} value={value}>{value} GB or more</option>
      ))}
    </Choice>
  );

  return (
    <div>
      <Group title="Price">
        <form onSubmit={setPrice} key={`${constraints.min_price}-${constraints.max_price}`} className="grid grid-cols-2 gap-2">
          <label className="text-sm"><span className="mb-1.5 block text-caption text-charcoal">From ₹</span>
            <input name="min_price" type="number" inputMode="numeric" min={1} max={10000000} defaultValue={constraints.min_price ?? ""} placeholder={options.price_min ? String(Math.floor(options.price_min)) : ""} className="field" />
          </label>
          <label className="text-sm"><span className="mb-1.5 block text-caption text-charcoal">To ₹</span>
            <input name="max_price" type="number" inputMode="numeric" min={1} max={10000000} defaultValue={constraints.max_price ?? ""} placeholder={options.price_max ? String(Math.ceil(options.price_max)) : ""} className="field" />
          </label>
          <button type="submit" className="button-quiet col-span-2">Set price</button>
        </form>
      </Group>
      <Group title="Must have">
        {FLAGS.map(({ key, label }) => (
          <label key={key} className={CHECK_ROW}>
            <input
              type="checkbox" className="check" checked={constraints[key] === true}
              onChange={(event) => go(withConstraint(state, key, event.target.checked ? true : null))}
            />
            {label}
          </label>
        ))}
      </Group>
      <div className="space-y-5 border-t border-hairline py-6">
        {minimum("min_ram_gb", "RAM", options.ram_gb)}
        {minimum("min_storage_gb", "Storage", options.storage_gb)}
        <Choice label="Water resistance" value={constraints.water_resistance ?? ""} onChange={(value) => go(withConstraint(state, "water_resistance", value || null))}>
          <option value="">Any</option>
          {[...new Set([...options.water_ratings, ...(constraints.water_resistance ? [constraints.water_resistance] : [])])].map((rating) => (
            <option key={rating} value={rating}>{rating} or better</option>
          ))}
        </Choice>
      </div>
      <Group title="Brand">
        {options.brands.map((brand) => (
          <label key={brand.name} className={CHECK_ROW}>
            <input
              type="checkbox" className="check"
              checked={constraints.brands_include.some((b) => b.toLowerCase() === brand.name.toLowerCase())}
              onChange={() => toggleBrand(brand.name)}
            />
            <span className="flex-1">{brand.name}</span>
            <span className="text-caption tabular-nums text-charcoal">{brand.count}</span>
          </label>
        ))}
      </Group>
    </div>
  );
}

type FiltersProps = { state: ShoppingState; options: FilterOptions; asked?: string | null; count: number; total: number };

/** Always open beside the results on wide screens. */
export function FilterSidebar(props: Omit<FiltersProps, "total" | "count">) {
  return <section aria-label="Filters" className="hidden w-60 shrink-0 lg:block"><FilterPanel {...props} /></section>;
}

/** The same filters in a drawer on smaller screens. Results update behind it. */
export function FilterDrawer({ state, options, asked, count, total }: FiltersProps) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  return (
    <div className="lg:hidden">
      <button type="button" aria-haspopup="dialog" onClick={() => setOpen(true)} className="button-quiet">
        Filters{count ? ` (${count})` : ""}
      </button>
      <Drawer
        open={open} onClose={() => setOpen(false)} side="left" label="Filters"
        footer={
          <div className="grid grid-cols-2 gap-2">
            <button type="button" className="button-quiet" disabled={count === 0} onClick={() => router.push(searchHref({ ...state, constraints: EMPTY_STATE.constraints }, asked), { scroll: false })}>Clear filters</button>
            <button type="button" className="button-primary" onClick={() => setOpen(false)}>Show {total} {total === 1 ? "phone" : "phones"}</button>
          </div>
        }
      >
        {open && <FilterPanel state={state} options={options} asked={asked} />}
      </Drawer>
    </div>
  );
}
