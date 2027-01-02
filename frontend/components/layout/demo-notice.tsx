import type { CatalogueInfo } from "@/types/api";

/** On every page. What is on the shelves, and that none of it can be bought. */
export function DemoNotice({ catalogue }: { catalogue: CatalogueInfo | null }) {
  return (
    <p className="bg-paper px-5 py-2 text-center text-caption text-charcoal">
      {catalogue?.is_demonstration ? "Demonstration catalogue" : "Demonstration shop"}{catalogue?.source_info?.licence && <span className="max-sm:hidden"> · Real product records from 2021</span>} · No purchases available
    </p>
  );
}
