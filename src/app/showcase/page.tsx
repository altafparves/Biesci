import type { Metadata } from "next";
import Image from "next/image";
import { InfoPage } from "@/components/site/InfoPage";
import { DEMO_ACCOUNTS, FEATURES, LINKS, VIDEO_URL, type FeatureStatus } from "@/content/site";

export const metadata: Metadata = { title: "Showcase | Biesci" };

const SCREENS = [
  { src: "/screens/landing.png", alt: "Biesci landing page with the headline and call to action", caption: "Landing page" },
  { src: "/screens/home.png", alt: "Home page listing course workspaces and a global search bar", caption: "Home: one workspace per course" },
  {
    src: "/screens/workspace.png",
    alt: "Workspace with the Sources panel, the Topic map heatmap and Lecturer dossier, and the Studio panel",
    caption: "Workspace: Sources, insights and Studio panels",
  },
];

const ARCH = [
  { title: "Browser", note: "Student" },
  { title: "Vercel", note: "Next.js + Tailwind frontend" },
  { title: "FastAPI on VPS", note: "REST API, worker, plan limits" },
  { title: "Data and AI", note: "SQL database, file storage, OCR, LLMs" },
];

const EVIDENCE = [
  { title: "CI/CD", text: "GitHub Actions runs lint, typecheck, build and pytest on every push and PR, then deploys a Vercel preview or production." },
  { title: "Protected main", text: "Work flows feat/* → dev → main by pull request. Direct pushes to main are blocked." },
  { title: "Backend tests", text: "11 pytest files cover schema, auth, AI worker, uploads and OCR, tagging, insights, practice sets, search, export and plans." },
  { title: "Documented API", text: "Interactive OpenAPI docs are served by the backend." },
];

const STATUS_LABEL: Record<FeatureStatus, string> = { done: "Done", "in-progress": "In progress", planned: "Planned" };
const STATUS_STYLE: Record<FeatureStatus, string> = {
  done: "bg-success-bg text-rate-good-ink",
  "in-progress": "bg-warn-bg text-rate-mid-ink",
  planned: "bg-skeleton text-muted",
};

export default function ShowcasePage() {
  return (
    <InfoPage
      title="Project showcase"
      intro="Design, architecture, data model and engineering practice behind Biesci, in one place."
    >
      <section aria-labelledby="screens">
        <h2 id="screens" className="font-serif text-3xl">
          Product
        </h2>
        <div className="mt-6 flex flex-col gap-8">
          {SCREENS.map((s) => (
            <figure key={s.src}>
              <Image src={s.src} alt={s.alt} width={1440} height={900} className="w-full rounded-2xl border border-line" />
              <figcaption className="mt-2 text-sm text-muted">{s.caption}</figcaption>
            </figure>
          ))}
        </div>
      </section>

      {VIDEO_URL && (
        <section aria-labelledby="video">
          <h2 id="video" className="font-serif text-3xl">
            Demo video
          </h2>
          <a href={VIDEO_URL} target="_blank" rel="noreferrer" className="mt-4 inline-block text-brand-deep underline">
            Watch the demo
          </a>
        </section>
      )}

      {DEMO_ACCOUNTS.length > 0 && (
        <section aria-labelledby="demo" className="rounded-2xl border border-line bg-subtle p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="demo" className="font-serif text-2xl">
              Try the demo
            </h2>
            <a
              href={LINKS.demoZip}
              download
              className="rounded-full bg-brand px-3.5 py-1.5 text-xs font-medium text-white transition hover:bg-brand-deep"
            >
              Download sample exam papers (ZIP)
            </a>
          </div>
          <p className="mt-2 text-sm text-muted">
            Use the Cram account to inspect a completed workspace right away, or use Ace with the sample ZIP to test the full upload flow. Newly registered accounts automatically start on the Ace plan for full evaluation; use the Free or Cram accounts below to verify tier limits.
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-line text-muted">
                  <th className="py-1.5 pr-3 font-medium">Plan</th>
                  <th className="py-1.5 pr-3 font-medium">Email</th>
                  <th className="py-1.5 pr-3 font-medium">Password</th>
                  <th className="py-1.5 font-medium">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {DEMO_ACCOUNTS.map((acc) => (
                  <tr key={acc.email}>
                    <td className="py-2 pr-3 font-medium text-ink">{acc.plan}</td>
                    <td className="py-2 pr-3">
                      <code className="rounded bg-surface px-1.5 py-0.5 text-ink">{acc.email}</code>
                    </td>
                    <td className="py-2 pr-3">
                      <code className="rounded bg-surface px-1.5 py-0.5 text-ink">{acc.password}</code>
                    </td>
                    <td className="py-2 text-muted">{acc.state}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section aria-labelledby="arch">
        <h2 id="arch" className="font-serif text-3xl">
          Architecture
        </h2>
        <ol className="mt-6 grid gap-3 sm:grid-cols-4">
          {ARCH.map((box, i) => (
            <li key={box.title} className="relative rounded-2xl border border-line bg-subtle p-4">
              <p className="text-xs text-muted">Step {i + 1}</p>
              <h3 className="mt-1 text-lg">{box.title}</h3>
              <p className="mt-1 text-sm text-muted">{box.note}</p>
            </li>
          ))}
        </ol>
        <p className="mt-4 text-sm text-muted">
          The frontend calls the backend over HTTPS at {LINKS.backend.replace("https://", "")}. Long jobs (OCR, tagging, insights) run in
          a background worker and report progress back to the page.
        </p>
      </section>

      <section aria-labelledby="erd">
        <h2 id="erd" className="font-serif text-3xl">
          Data model (ERD)
        </h2>
        <p className="mt-3 text-sm text-muted">
          12 tables. Every workspace-owned table references its workspace, so each student only ever sees their own data. Key columns
          are shown.
        </p>
        <div className="mt-6 overflow-x-auto rounded-2xl border border-line bg-white p-4">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/erd.svg" alt="Entity relationship diagram of the 12 Biesci database tables, centred on users and workspaces" className="mx-auto h-auto min-w-[1400px] max-w-none" />
        </div>
        <p className="mt-3 text-sm">
          <a href="/erd.svg" target="_blank" rel="noreferrer" className="text-brand-deep underline">
            Open the ERD full size
          </a>
        </p>
      </section>

      <section aria-labelledby="design">
        <h2 id="design" className="font-serif text-3xl">
          Design
        </h2>
        <p className="mt-3 max-w-[680px] leading-7">
          The interface was designed in Figma first (colour tokens, Instrument Serif and Sans, light surfaces with radial glows) and then
          sliced into React and Tailwind components.
        </p>
        <a href={LINKS.figma} target="_blank" rel="noreferrer" className="mt-3 inline-block text-brand-deep underline">
          Open the Figma file
        </a>
      </section>

      <section aria-labelledby="evidence">
        <h2 id="evidence" className="font-serif text-3xl">
          Engineering practice
        </h2>
        <ul className="mt-6 grid gap-4 sm:grid-cols-2">
          {EVIDENCE.map((item) => (
            <li key={item.title} className="rounded-2xl border border-line p-5">
              <h3 className="text-lg">{item.title}</h3>
              <p className="mt-2 text-sm leading-5 text-muted">{item.text}</p>
            </li>
          ))}
        </ul>
        <p className="mt-4 flex flex-wrap gap-5 text-sm">
          <a href={LINKS.apiDocs} target="_blank" rel="noreferrer" className="text-brand-deep underline">
            API documentation
          </a>
          <a href={LINKS.repo} target="_blank" rel="noreferrer" className="text-brand-deep underline">
            Source code on GitHub
          </a>
        </p>
      </section>

      <section aria-labelledby="features">
        <h2 id="features" className="font-serif text-3xl">
          Feature status
        </h2>
        <ul className="mt-6 divide-y divide-line rounded-2xl border border-line">
          {FEATURES.map((f) => (
            <li key={f.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-5 py-3">
              <span className="w-8 text-sm text-muted">{f.id}</span>
              <span className="flex-1 text-sm">
                {f.name}
                {f.note && <span className="block text-xs text-muted">{f.note}</span>}
              </span>
              <span className={`rounded-full px-3 py-1 text-xs ${STATUS_STYLE[f.status]}`}>{STATUS_LABEL[f.status]}</span>
            </li>
          ))}
        </ul>
      </section>
    </InfoPage>
  );
}
