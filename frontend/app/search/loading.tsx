export default function Loading() {
  return (
    <div className="page pt-8 lg:pt-12" role="status">
      <p className="title animate-pulse">Searching the catalogue…</p>
      <div className="mt-10 grid grid-cols-2 gap-x-4 gap-y-12 border-t border-hairline pt-8 lg:ml-72 lg:grid-cols-3 lg:gap-x-6">
        {Array.from({ length: 6 }, (_, index) => (
          <div key={index}>
            <div className="skeleton aspect-[4/5]" />
            <div className="skeleton mt-4 h-5 w-2/3" />
            <div className="skeleton mt-2 h-5 w-1/3" />
          </div>
        ))}
      </div>
    </div>
  );
}
