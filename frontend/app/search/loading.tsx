export default function Loading() {
  return (
    <div className="page py-8" role="status" aria-label="Searching">
      <div className="h-9 w-64 animate-pulse bg-line" />
      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:ml-68 xl:grid-cols-3">
        {Array.from({ length: 6 }, (_, index) => <div key={index} className="h-72 animate-pulse border border-line bg-card" />)}
      </div>
    </div>
  );
}
