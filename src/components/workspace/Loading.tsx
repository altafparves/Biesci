// Small loading building blocks shared by the workspace panels.

export function Spinner({ className = "h-4 w-4" }: { className?: string }) {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className={`${className} animate-spin text-brand`} fill="none">
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="3" opacity="0.2" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

export function SkeletonLine({ className = "" }: { className?: string }) {
  return <span aria-hidden className={`skeleton-shimmer block rounded-full ${className}`} />;
}

// A bar that fills to `value` (0-100), or slides back and forth while the length is unknown.
export function ProgressBar({ value, label }: { value?: number; label: string }) {
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={value === undefined ? undefined : Math.round(value)}
      className="h-1.5 overflow-hidden rounded-full bg-surface"
    >
      {value === undefined ? (
        <div className="progress-indeterminate h-full rounded-full bg-brand" />
      ) : (
        <div className="h-full rounded-full bg-brand transition-[width] duration-500" style={{ width: `${Math.max(value, 4)}%` }} />
      )}
    </div>
  );
}

// Placeholder for the insight cards while papers are read and insights are generated.
export function InsightsSkeleton({ message }: { message: string }) {
  return (
    <div aria-busy="true" className="space-y-6">
      <p role="status" className="flex items-center gap-2 text-[15px] text-muted">
        <Spinner /> {message}
      </p>
      {[0, 1, 2].map((i) => (
        <section key={i} className="rounded-[28px] bg-surface p-6 shadow-sm">
          <SkeletonLine className="h-5 w-40" />
          <SkeletonLine className="mt-2 h-3 w-64 max-w-full" />
          <div className="mt-6 space-y-3">
            <SkeletonLine className="h-4 w-full" />
            <SkeletonLine className="h-4 w-11/12" />
            <SkeletonLine className="h-4 w-3/4" />
          </div>
        </section>
      ))}
    </div>
  );
}
