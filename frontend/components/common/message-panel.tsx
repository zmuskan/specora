import type { ReactNode } from "react";

/** One look for empty, error and clarification states. */
export function MessagePanel({ title, children, actions }: { title: string; children?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="border-l-4 border-brand bg-card p-6 sm:p-8">
      <h2 className="text-xl font-bold">{title}</h2>
      {children && <div className="mt-2 max-w-prose text-muted">{children}</div>}
      {actions && <div className="mt-5 flex flex-wrap gap-3">{actions}</div>}
    </div>
  );
}
