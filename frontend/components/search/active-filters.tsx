import Link from "next/link";

import type { Chip } from "@/lib/search-state";

export function ActiveFilters({ chips }: { chips: Chip[] }) {
  if (chips.length === 0) return null;
  return (
    <ul aria-label="Active filters" className="flex flex-wrap items-center gap-2">
      {chips.map((chip) => (
        <li key={chip.id}>
          <Link
            href={chip.href}
            aria-label={`Remove ${chip.label}`}
            className="inline-flex min-h-9 items-center gap-2 rounded-sm border border-brand bg-tint px-2.5 text-sm font-medium text-brand-dark hover:bg-card"
          >
            {chip.label}
            <span aria-hidden="true">×</span>
          </Link>
        </li>
      ))}
      <li><Link href="/search" className="text-link inline-flex min-h-9 items-center px-1 text-sm">Clear all</Link></li>
    </ul>
  );
}
