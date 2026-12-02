const variants = {
  accent: "bg-accent text-ink",
  dark: "bg-night text-surface",
  subtle: "border border-line bg-subtle text-brand-deep",
  tint: "bg-tint-100 text-brand-deep",
};

export function Chip({
  variant = "accent",
  className = "",
  style,
  children,
}: {
  variant?: keyof typeof variants;
  className?: string;
  style?: React.CSSProperties;
  children: React.ReactNode;
}) {
  return (
    <span
      style={style}
      className={`inline-block whitespace-nowrap rounded-full px-3 py-1.5 text-[11px] leading-[14px] ${variants[variant]} ${className}`}
    >
      {children}
    </span>
  );
}
