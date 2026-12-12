"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { LandingLogo } from "./LandingLogo";
import { Button } from "./ui/Button";

const LINKS = [
  { href: "#product", label: "Product" },
  { href: "#how-it-works", label: "How it works" },
  { href: "#pricing", label: "Pricing" },
  { href: "/about", label: "About" },
];

export function Navbar() {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={`sticky top-0 z-50 border-b transition-[background-color,box-shadow,border-color] duration-300 ${
        scrolled
          ? "border-line/60 bg-page/80 shadow-[0_6px_24px_-12px_rgba(8,38,52,0.25)] backdrop-blur-md"
          : "border-transparent bg-page"
      }`}
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}>
      <nav
        aria-label="Main"
        className={`mx-auto flex max-w-[1440px] items-center gap-3 px-4 transition-[height] duration-300 ease-out lg:gap-8 lg:px-12 ${
          scrolled ? "h-14 lg:h-16" : "h-20 lg:h-24"
        }`}
      >
        <Link href="/" aria-label="Biesci home">
          <LandingLogo />
        </Link>
        <ul className="hidden gap-8 text-sm lg:flex">
          {LINKS.map((link) => (
            <li key={link.href}>
              <a href={link.href} className="hover:text-brand-deep">
                {link.label}
              </a>
            </li>
          ))}
        </ul>
        <span className="flex-1" />
        <Link href="/login" className="hidden text-sm hover:text-brand-deep lg:block">
          Sign in
        </Link>
        <Button href="/signup">Start free</Button>
        <button
          type="button"
          aria-label="Menu"
          aria-expanded={open}
          aria-controls="landing-menu"
          onClick={() => setOpen((v) => !v)}
          className="flex h-11 w-11 flex-col items-center justify-center gap-1 lg:hidden"
        >
          <span className="h-0.5 w-5 bg-ink" />
          <span className="h-0.5 w-5 bg-ink" />
        </button>
      </nav>

      <ul id="landing-menu" hidden={!open} className="border-t border-line bg-page px-4 py-2 lg:hidden">
        {[...LINKS, { href: "/login", label: "Sign in" }].map((link) => (
          <li key={link.href}>
            <a href={link.href} onClick={() => setOpen(false)} className="block py-3 text-base">
              {link.label}
            </a>
          </li>
        ))}
      </ul>
    </header>
  );
}
