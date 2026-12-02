// A tilted sheet of exam paper. `className` positions it; the inner box carries the float animation.
export function PaperCard({
  eyebrow,
  title,
  body,
  rotation = 0,
  delay = 0,
  className = "",
}: {
  eyebrow: string;
  title: string;
  body: string;
  rotation?: number; // degrees, clockwise
  delay?: number; // seconds, so neighbouring cards do not float in step
  className?: string;
}) {
  return (
    <div className={className} style={{ rotate: `${rotation}deg` }}>
      <div
        className="landing-float flex h-full flex-col gap-2 rounded-xl border border-line bg-surface p-4 text-left shadow-lg shadow-night/5"
        style={{ animationDelay: `${delay}s` }}
      >
        <p className="text-[11px] leading-[14px] text-muted">{eyebrow}</p>
        <p className="font-serif text-2xl leading-[30px]">{title}</p>
        <p className="text-xs leading-4 text-muted">{body}</p>
        <span className="h-1.5 w-full rounded-[3px] bg-skeleton" />
        <span className="h-1.5 w-4/5 rounded-[3px] bg-skeleton" />
      </div>
    </div>
  );
}
