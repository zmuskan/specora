import Link from "next/link";
import type { ReactNode } from "react";

import { ArrowIcon } from "./icons";

export function MoreLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} className="group/more inline-flex min-h-11 items-center gap-2.5 text-sm font-semibold transition-colors hover:text-forest">
      {children}
      <ArrowIcon className="size-4.5 transition-transform group-hover/more:translate-x-1" />
    </Link>
  );
}

export function SectionHeading({ title, note, more }: { title: ReactNode; note?: ReactNode; more?: { href: string; label: string } }) {
  return (
    <div className="flex flex-wrap items-end content-start justify-between gap-x-8 gap-y-2">
      <div className="max-w-2xl">
        <h2 className="title">{title}</h2>
        {note && <p className="mt-2 text-charcoal">{note}</p>}
      </div>
      {more && <MoreLink href={more.href}>{more.label}</MoreLink>}
    </div>
  );
}
