import type { CatalogueInfo } from "@/types/api";

export function DemoNotice({ catalogue }: { catalogue: CatalogueInfo | null }) {
  return (
    <p className="bg-paper px-5 py-2 text-center text-caption text-charcoal">
      {catalogue && !catalogue.is_demonstration ? "Demonstration shop" : "Demonstration catalogue"} · No purchases available
    </p>
  );
}
