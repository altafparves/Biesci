import Link from "next/link";
import type { ReactNode } from "react";
import { AccountMenu } from "@/components/AccountMenu";
import { Logo } from "@/components/Logo";

const NAV = [
  { href: "/about", label: "About" },
  { href: "/manual", label: "Manual" },
  { href: "/showcase", label: "Showcase" },
  { href: "/pricing", label: "Pricing" },
];

// Shared shell for the public About / Manual / Showcase pages.
export function InfoPage({
  title,
  intro,
  maxWidthClass = "max-w-[960px]",
  children,
}: {
  title: string;
  intro?: string;
  maxWidthClass?: string;
  children: ReactNode;
}) {
  return (
    <div className="min-h-screen bg-page text-ink">
      <header className="flex items-center justify-between gap-4 px-4 py-5 sm:px-8 print:hidden">
        <Link href="/" className="flex items-center gap-2">
          <Logo />
          <span className="font-serif text-[26px]">Biesci</span>
        </Link>
        <nav aria-label="Pages" className="hidden gap-6 text-sm sm:flex">
          {NAV.map((l) => (
            <Link key={l.href} href={l.href} className="hover:text-brand-deep hover:underline">
              {l.label}
            </Link>
          ))}
        </nav>
        <AccountMenu />
      </header>
      <main className={`mx-auto ${maxWidthClass} px-4 pb-20 pt-6 sm:px-8`}>
        <h1 className="font-serif text-4xl leading-tight sm:text-5xl">{title}</h1>
        {intro && <p className="mt-4 max-w-[640px] text-lg leading-7 text-muted">{intro}</p>}
        <div className="mt-10 flex flex-col gap-12">{children}</div>
      </main>
      <footer className="border-t border-line px-4 py-8 text-sm text-muted sm:px-8 print:hidden">
        <div className={`mx-auto flex ${maxWidthClass} flex-wrap items-center justify-between gap-4`}>
          <p>© 2026 Biesci. Built by Group Hallow, DTETI UGM.</p>
          <nav aria-label="Footer" className="flex gap-5">
            {NAV.map((l) => (
              <Link key={l.href} href={l.href} className="hover:text-ink hover:underline">
                {l.label}
              </Link>
            ))}
          </nav>
        </div>
      </footer>
    </div>
  );
}
