import Link from "next/link";
import { LandingLogo } from "./LandingLogo";

// Entries without an href have no page yet, so they are shown as plain text instead of dead links.
const COLUMNS: { title: string; items: { label: string; href?: string }[] }[] = [
  {
    title: "Product",
    items: [
      { label: "Topic Map", href: "#product" },
      { label: "Lecturer Dossier", href: "#product" },
      { label: "Exam Prediction", href: "#product" },
      { label: "Practice Sets", href: "#product" },
    ],
  },
  {
    title: "Resources",
    items: [
      { label: "How it works", href: "#how-it-works" },
      { label: "Pricing", href: "#pricing" },
      { label: "FAQ" },
      { label: "Changelog" },
    ],
  },
  {
    title: "Company",
    items: [{ label: "About" }, { label: "Contact" }, { label: "Group Hallow" }, { label: "DTETI UGM" }],
  },
  {
    title: "Legal",
    items: [
      { label: "Terms" },
      { label: "Privacy" },
      { label: "Data export", href: "/settings" },
      { label: "Delete account", href: "/settings" },
    ],
  },
];

export function Footer() {
  return (
    <footer className="bg-subtle">
      <div className="mx-auto max-w-[1440px] px-6 py-12 lg:px-12 lg:py-16">
        <div className="flex flex-col gap-8 lg:flex-row lg:gap-16">
          <div className="flex flex-1 flex-col items-start gap-4">
            <LandingLogo />
            <p className="text-sm leading-5 text-muted">
              Turn scattered past exams into a question bank, a topic map and a plan.
            </p>
          </div>
          <div className="flex flex-col gap-6 md:flex-row md:gap-16">
            {COLUMNS.map((column) => (
              <div key={column.title}>
                <h2 className="text-sm leading-4">{column.title}</h2>
                <ul className="mt-3 flex flex-col gap-3 text-sm leading-5 text-muted">
                  {column.items.map(({ label, href }) => (
                    <li key={label}>
                      {!href ? (
                        label
                      ) : href.startsWith("#") ? (
                        <a href={href} className="hover:text-ink">
                          {label}
                        </a>
                      ) : (
                        <Link href={href} className="hover:text-ink">
                          {label}
                        </Link>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
        <div className="mt-8 flex flex-col gap-2 border-t border-line pt-8 text-[11px] leading-[14px] text-muted lg:mt-12 lg:flex-row lg:justify-between lg:pt-12">
          <p>© 2026 Biesci. Built by Group Hallow, DTETI UGM.</p>
          <p>Made for students, by students.</p>
        </div>
      </div>
    </footer>
  );
}
