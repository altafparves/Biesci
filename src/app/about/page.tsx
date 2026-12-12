import type { Metadata } from "next";
import { InfoPage } from "@/components/site/InfoPage";
import { LINKS, STACK, TEAM, VIDEO_URL } from "@/content/site";

export const metadata: Metadata = { title: "About | Biesci" };

const LINK_ROWS = [
  { label: "Live website", href: LINKS.frontend },
  { label: "Demo video (YouTube)", href: VIDEO_URL },
  { label: "Sample exam papers (ZIP)", href: LINKS.demoZip },
  { label: "API documentation", href: LINKS.apiDocs },
  { label: "Source code (GitHub)", href: LINKS.repo },
  { label: "Figma design", href: LINKS.figma },
];

export default function AboutPage() {
  return (
    <InfoPage
      title="About Biesci"
      intro="Biesci turns scattered past exam files into a searchable question bank, a topic map and a study plan for each course."
    >
      <section aria-labelledby="problem">
        <h2 id="problem" className="font-serif text-3xl">
          The problem
        </h2>
        <p className="mt-3 max-w-[680px] leading-7">
          Students keep old exams as PDFs, phone photos and screenshots spread across chats and folders. It is hard to see which topics
          come back every year or how a lecturer tends to write questions. Biesci reads those files with OCR, tags each question by
          topic with a confidence score, and lets you review the uncertain ones. It then builds a cross-year Topic Map, a Lecturer
          Dossier, ranked Exam Predictions and Practice Sets that match the lecturer&apos;s style.
        </p>
      </section>

      <section aria-labelledby="team">
        <h2 id="team" className="font-serif text-3xl">
          The team: Group Hallow
        </h2>
        <p className="mt-3 text-muted">Web Application Development, DTETI, Universitas Gadjah Mada.</p>
        <ul className="mt-6 grid gap-5 sm:grid-cols-2">
          {TEAM.map((member) => (
            <li key={member.name} className="rounded-2xl border border-line bg-subtle p-6">
              <h3 className="text-xl">{member.name}</h3>
              <p className="mt-1 text-sm font-medium text-brand-deep">{member.role}</p>
              <ul className="mt-4 list-disc space-y-2 pl-5 text-sm leading-5">
                {member.focus.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="stack">
        <h2 id="stack" className="font-serif text-3xl">
          How it is built
        </h2>
        <dl className="mt-6 divide-y divide-line rounded-2xl border border-line">
          {STACK.map((row) => (
            <div key={row.layer} className="grid gap-1 px-5 py-3 sm:grid-cols-[200px_1fr]">
              <dt className="text-sm font-medium">{row.layer}</dt>
              <dd className="text-sm text-muted">{row.tech}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-4 text-sm">
          More detail, the ERD and the architecture diagram are on the{" "}
          <a href="/showcase" className="text-brand-deep underline">
            Showcase
          </a>{" "}
          page.
        </p>
      </section>

      <section aria-labelledby="links">
        <h2 id="links" className="font-serif text-3xl">
          Links
        </h2>
        <ul className="mt-4 space-y-2">
          {LINK_ROWS.map((row) => (
            <li key={row.href}>
              <a href={row.href} target="_blank" rel="noreferrer" className="text-brand-deep underline">
                {row.label}
              </a>
            </li>
          ))}
        </ul>
      </section>
    </InfoPage>
  );
}
