"use client";

import { useRouter } from "next/navigation";
import { startTransition, useOptimistic, useState, type FormEvent, type ReactNode } from "react";

import { Drawer } from "@/components/common/drawer";
import { ChevronIcon } from "@/components/common/icons";
import { EMPTY_STATE, searchHref, withAttribute, withConstraint } from "@/lib/search-state";
import { countOf } from "@/lib/words";
import type { Category, Facet, FilterOptions, ShoppingState } from "@/types/api";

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

/** A tick box with how many products it leads to. */
function Check({ label, count, checked, onChange }: { label: string; count?: number; checked: boolean; onChange: (on: boolean) => void }) {
  return (
    <label className={CHECK_ROW}>
      <input type="checkbox" className="check" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      <span className="flex-1">{label}</span>
      {count !== undefined && <span className="text-caption tabular-nums text-charcoal">{count.toLocaleString("en-IN")}</span>}
    </label>
  );
}

/** A long list shows its first few. Anything ticked further down keeps the rest open. */
function Checks({ items }: { items: { key: string; label: string; count: number; checked: boolean; onChange: (on: boolean) => void }[] }) {
  const rest = items.slice(SHOWN);
  const row = (item: (typeof items)[number]) => <Check key={item.key} label={item.label} count={item.count} checked={item.checked} onChange={item.onChange} />;
  return (
    <>
      {items.slice(0, SHOWN).map(row)}
      {rest.length > 0 && (
        <details className="group/more" open={rest.some((item) => item.checked) || undefined}>
          <summary className="text-link inline-flex min-h-10 items-center text-sm"><span className="group-open/more:hidden">{rest.length} more</span><span className="hidden group-open/more:inline">Fewer</span></summary>
          {rest.map(row)}
        </details>
      )}
    </>
  );
}
const SHOWN = 7;

type Flag = "supports_5g" | "supports_nfc" | "wireless_charging" | "in_stock";
const PHONE_FLAGS: { key: Flag; label: string }[] = [
  { key: "supports_5g", label: "5G" },
  { key: "supports_nfc", label: "NFC" },
  { key: "wireless_charging", label: "Wireless charging" },
];

const numberOrNull = (value: FormDataEntryValue | null) => {
  const number = Number(value);
  return value && Number.isInteger(number) && number > 0 ? number : null;
};

/** One limit on a measured fact. It applies on Enter or when the field is left. */
function Limit({ facet, value, onChange }: { facet: Facet; value: string | undefined; onChange: (value: string | null) => void }) {
  const sign = facet.type === "max" ? "<=" : ">=";
  const now = value?.startsWith(sign) ? value.slice(2) : "";
  const apply = (text: string) => {
    const number = Number(text);
    if (text === now) return;
    onChange(text && Number.isFinite(number) && number > 0 ? `${sign}${Math.round(number * 1000) / 1000}` : null);
  };
  const edge = facet.type === "max" ? facet.high : facet.low;
  return (
    <form key={now} onSubmit={(event) => { event.preventDefault(); apply(String(new FormData(event.currentTarget).get("limit") ?? "")); }}>
      <label className="flex items-center justify-between gap-3 text-sm">
        <span>{facet.label}<span className="block text-caption text-charcoal">{facet.type === "max" ? "up to" : "at least"}{facet.unit && `, in ${facet.unit}`}</span></span>
        <input name="limit" type="number" inputMode="decimal" min={0} step="any" max={1000000} defaultValue={now} placeholder={edge === null ? "" : String(Number(edge.toFixed(1)))} onBlur={(event) => event.target.validity.valid && apply(event.target.value)} className="field max-w-24" />
      </label>
    </form>
  );
}

export function FilterPanel({ state: loaded, options, categories, asked }: PanelProps) {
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

  const toggled = (list: string[], name: string) => {
    const same = (item: string) => item.toLowerCase() === name.toLowerCase();
    return list.some(same) ? list.filter((item) => !same(item)) : [...list, name];
  };
  const has = (list: string[], name: string) => list.some((item) => item.toLowerCase() === name.toLowerCase());

  const minimum = (key: "min_ram_gb" | "min_storage_gb", label: string, values: number[]) => (
    <Choice label={label} value={constraints[key] ?? ""} onChange={(value) => go(withConstraint(state, key, numberOrNull(value)))}>
      <option value="">Any</option>
      {[...new Set([...values, ...(constraints[key] ? [constraints[key]] : [])])].sort((a, b) => a - b).map((value) => (
        <option key={value} value={value}>{value} GB or more</option>
      ))}
    </Choice>
  );

  // The shelf in view: chosen outright, or the one the chosen kind stands on.
  const shelf = categories.find((item) => constraints.categories.includes(item.key) || item.kinds.some((kind) => constraints.kinds.includes(kind.key)));
  /** A different shelf has different facts, so requirements about the old one are left behind. */
  const toShelf = (key: string | null) =>
    go({ ...state, constraints: { ...constraints, categories: key ? [key] : [], kinds: [], attributes: {} } });
  const facets = options.facets;
  const flags = facets.filter((facet) => facet.type === "flag" && (facet.options.some((item) => item.value === "Yes") || facet.key in constraints.attributes));
  const limits = facets.filter((facet) => facet.type === "min" || facet.type === "max");
  const lists = facets.filter((facet) => facet.type === "options");
  const phones = options.ram_gb.length > 0 && (categories.length === 1 || shelf?.key === "phones");
  const priced = options.price_min !== null || constraints.min_price !== null || constraints.max_price !== null;
  const groups = [...new Set(categories.map((item) => item.group))];

  return (
    <div>
      <Group title={shelf ? shelf.label : "Category"}>
        {shelf ? (
          <>
            {shelf.kinds.length > 1 && (
              <Checks items={shelf.kinds.map((kind) => ({
                ...kind, checked: constraints.kinds.includes(kind.key),
                onChange: () => {
                  const kinds = toggled(constraints.kinds, kind.key);
                  go({ ...state, constraints: { ...constraints, kinds, categories: kinds.length ? [] : [shelf.key] } });
                },
              }))} />
            )}
            <button type="button" onClick={() => toShelf(null)} className="text-link min-h-10 text-sm">All categories</button>
          </>
        ) : groups.map((group) => (
          <details key={group} className="group/shelf border-b border-hairline last:border-b-0">
            <summary className="flex min-h-10 items-center justify-between text-sm transition-colors hover:text-forest">{group}<ChevronIcon className="size-3.5 transition-transform group-open/shelf:rotate-180" /></summary>
            <ul className="pb-2">
              {categories.filter((item) => item.group === group).map((item) => (
                <li key={item.key}>
                  <button type="button" onClick={() => toShelf(item.key)} className="flex min-h-9 w-full items-center justify-between gap-3 text-left text-sm text-charcoal transition-colors hover:text-forest">
                    {item.label}<span className="text-caption tabular-nums">{item.count.toLocaleString("en-IN")}</span>
                  </button>
                </li>
              ))}
            </ul>
          </details>
        ))}
      </Group>
      {priced && (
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
      )}
      {(phones || flags.length > 0 || constraints.in_stock) && (
        <Group title="Must have">
          {(options.price_min !== null || constraints.in_stock) && <Check label="In stock" checked={constraints.in_stock === true} onChange={(on) => go(withConstraint(state, "in_stock", on ? true : null))} />}
          {phones && PHONE_FLAGS.map(({ key, label }) => (
            <Check key={key} label={label} checked={constraints[key] === true} onChange={(on) => go(withConstraint(state, key, on ? true : null))} />
          ))}
          {flags.map((facet) => (
            <Check
              key={facet.key} label={facet.label} count={facet.options.find((item) => item.value === "Yes")?.count ?? 0}
              checked={constraints.attributes[facet.key] === "yes"} onChange={(on) => go(withAttribute(state, facet.key, on ? "yes" : null))}
            />
          ))}
        </Group>
      )}
      {phones && (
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
      )}
      {limits.length > 0 && (
        <Group title="Measurements">
          <div className="space-y-4">{limits.map((facet) => <Limit key={facet.key} facet={facet} value={constraints.attributes[facet.key]} onChange={(value) => go(withAttribute(state, facet.key, value))} />)}</div>
        </Group>
      )}
      {lists.map((facet) => {
        const chosen = constraints.attributes[facet.key]?.split("|") ?? [];
        return (
          <Group key={facet.key} title={facet.label}>
            <Checks items={facet.options.map((item) => ({
              key: item.value, label: item.value, count: item.count, checked: has(chosen, item.value),
              onChange: () => go(withAttribute(state, facet.key, toggled(chosen, item.value).join("|") || null)),
            }))} />
          </Group>
        );
      })}
      {options.brands.length > 1 && (
        <Group title="Brand">
          <Checks items={options.brands.map((brand) => ({
            key: brand.name, label: brand.name, count: brand.count, checked: has(constraints.brands_include, brand.name),
            onChange: () => go(withConstraint(state, "brands_include", toggled(constraints.brands_include, brand.name))),
          }))} />
        </Group>
      )}
    </div>
  );
}

type PanelProps = { state: ShoppingState; options: FilterOptions; categories: Category[]; asked?: string | null };
type DrawerProps = PanelProps & { count: number; total: number };

/** Always open beside the results on wide screens. */
export function FilterSidebar(props: PanelProps) {
  return <section aria-label="Filters" className="hidden w-60 shrink-0 lg:block"><FilterPanel {...props} /></section>;
}

/** The same filters in a drawer on smaller screens. Results update behind it. */
export function FilterDrawer({ state, options, categories, asked, count, total }: DrawerProps) {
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
            <button type="button" className="button-primary" onClick={() => setOpen(false)}>Show {countOf(total)}</button>
          </div>
        }
      >
        {open && <FilterPanel state={state} options={options} categories={categories} asked={asked} />}
      </Drawer>
    </div>
  );
}
