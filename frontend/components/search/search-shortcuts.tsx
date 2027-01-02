import Link from "next/link";

import { queryHref, SHORTCUTS } from "@/lib/shortcuts";

export function SearchShortcuts({ onChoose }: { onChoose?: () => void }) {
  return (
    <ul aria-label="Example searches" className="flex flex-wrap gap-x-6">
      {SHORTCUTS.map((text) => (
        <li key={text}>
          <Link href={queryHref(text)} onClick={onChoose} className="inline-flex min-h-10 items-center text-sm text-charcoal in-[.on-dark]:text-porcelain/80 in-[.on-dark]:hover:text-white underline decoration-transparent underline-offset-[5px] transition-colors hover:text-ink hover:decoration-grey">
            {text}
          </Link>
        </li>
      ))}
    </ul>
  );
}
