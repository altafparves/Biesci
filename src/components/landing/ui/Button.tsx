import Link from "next/link";

const variants = {
  "primary-yellow": "bg-accent text-ink",
  dark: "bg-night text-surface",
  outline: "border border-line text-ink",
};

// Pill-shaped call to action. Hrefs starting with "#" scroll within the page.
export function Button({
  href,
  variant = "primary-yellow",
  className = "",
  children,
}: {
  href: string;
  variant?: keyof typeof variants;
  className?: string;
  children: React.ReactNode;
}) {
  const classes = `inline-flex items-center justify-center gap-2 rounded-full px-6 py-3 text-base leading-5 transition-opacity hover:opacity-85 ${variants[variant]} ${className}`;
  if (href.startsWith("#")) {
    return (
      <a href={href} className={classes}>
        {children}
      </a>
    );
  }
  return (
    <Link href={href} className={classes}>
      {children}
    </Link>
  );
}
