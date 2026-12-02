"use client";

import Link from "next/link";
import { useState } from "react";
import { LandingLogo } from "./LandingLogo";
import { Button } from "./ui/Button";

const LINKS = [
  { href: "#product", label: "Product" },
  { href: "#how-it-works", label: "How it works" },
  { href: "#pricing", label: "Pricing" },
];

export function Navbar() {
  const [open, setOpen] = useState(false);

  return (
    <header className="border-b border-line" onKeyDown={(e) => e.key === "Escape" && setOpen(false)}>
      <nav
        aria-label="Main"
        className="mx-auto flex h-[124px] max-w-[1440px] items-center gap-3 px-4 lg:h-[140px] lg:gap-8 lg:px-12"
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

      <ul id="landing-menu" hidden={!open} className="border-t border-line px-4 py-2 lg:hidden">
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
