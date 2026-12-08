// Small eyebrow label above a large serif section heading.
export function SectionHeader({
  eyebrow,
  heading,
  className = "",
}: {
  eyebrow: string;
  heading: React.ReactNode;
  className?: string;
}) {
  return (
    <header data-reveal="in" className={`flex flex-col gap-4 ${className}`}>
      <p className="text-[11px] uppercase leading-[14px] text-brand-deep">{eyebrow}</p>
      <h2 className="font-serif text-[44px] leading-[48px] tracking-[-0.015em] lg:text-[64px] lg:leading-[64px]">
        {heading}
      </h2>
    </header>
  );
}
