import type { ReactNode } from "react";

/** One look for empty, error and clarification states. */
export function MessagePanel({ title, children, actions }: { title: string; children?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="border-y border-hairline py-14 sm:py-20">
      <h2 className="title max-w-xl">{title}</h2>
      {children && <div className="mt-3 max-w-prose text-charcoal">{children}</div>}
      {actions && <div className="mt-7 flex flex-wrap gap-3">{actions}</div>}
    </div>
  );
}
