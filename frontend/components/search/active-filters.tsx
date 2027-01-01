import Link from "next/link";

import { CloseIcon } from "@/components/common/icons";
import type { Chip } from "@/lib/search-state";

export function ActiveFilters({ chips }: { chips: Chip[] }) {
  if (chips.length === 0) return null;
  return (
    <ul aria-label="Active filters" className="flex flex-wrap items-center gap-2">
      {chips.map((chip) => (
        <li key={chip.id}>
          <Link href={chip.href} aria-label={`Remove ${chip.label}`} className="inline-flex min-h-9 items-center gap-1.5 rounded-[2px] bg-moss pl-3 pr-2 text-sm text-forest transition-colors hover:bg-forest hover:text-white">
            {chip.label}
            <CloseIcon className="size-3.5" />
          </Link>
        </li>
      ))}
      <li><Link href="/search" className="text-link inline-flex min-h-9 items-center px-2 text-sm">Clear all</Link></li>
    </ul>
  );
}
