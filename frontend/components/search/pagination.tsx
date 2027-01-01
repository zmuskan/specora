import Link from "next/link";

type Props = { page: number; pageSize: number; total: number; params: URLSearchParams };

export function Pagination({ page, pageSize, total, params }: Props) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages === 1) return null;
  const href = (target: number) => {
    const next = new URLSearchParams(params);
    next.set("page", String(target));
    return `/search?${next}`;
  };
  return (
    <nav aria-label="Pages" className="mt-16 flex border-t border-hairline pt-6 items-center justify-between gap-4">
      {page > 1 ? <Link className="button-quiet" href={href(page - 1)}>Previous</Link> : <span className="w-24" />}
      <span className="text-sm tabular-nums text-charcoal">Page {page.toLocaleString("en-IN")} of {pages.toLocaleString("en-IN")}</span>
      {page < pages ? <Link className="button-quiet" href={href(page + 1)}>Next</Link> : <span className="w-24" />}
    </nav>
  );
}
