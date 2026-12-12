import type { Metadata } from "next";
import Link from "next/link";
import { ManualFaq } from "@/components/manual/ManualFaq";
import { ManualSpotlight } from "@/components/manual/ManualSpotlight";
import { ManualToc } from "@/components/manual/ManualToc";
import { InfoPage } from "@/components/site/InfoPage";
import { MANUAL, MANUAL_FAQS, QUICK_START_PHASES, WORKSPACE_PANELS } from "@/content/manual";
import { DEMO_ACCOUNTS, LINKS, VIDEO_URL } from "@/content/site";

export const metadata: Metadata = { title: "Manual | Biesci" };

export default function ManualPage() {
  return (
    <InfoPage
      title="How to use Biesci"
      intro={`A short guide from first login to your first practice set. The website is at ${LINKS.frontend.replace("https://", "")}.`}
      maxWidthClass="max-w-[1160px]"
    >
      {/* 3-phase Quick start summary card */}
      <section aria-label="Quick start" className="rounded-2xl border border-line bg-subtle p-6 shadow-sm">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="font-serif text-2xl">Quick start</h2>
          <p className="text-xs text-muted">3 phases from sign-up to practice</p>
        </div>

        <ol className="mt-4 grid gap-4 list-none sm:grid-cols-3">
          {QUICK_START_PHASES.map((item, idx) => (
            <li key={item.title} className="rounded-2xl border border-line bg-surface p-4 shadow-sm">
              <div className="flex items-center gap-2">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-accent text-xs font-medium text-ink tabular-nums">
                  {idx + 1}
                </span>
                <span className="text-[11px] font-medium uppercase tracking-wide text-muted">{item.phase}</span>
              </div>
              <h3 className="mt-2 font-serif text-xl">{item.title}</h3>
              <p className="mt-1 text-sm leading-6 text-muted">{item.description}</p>
            </li>
          ))}
        </ol>

        <div className="mt-5 rounded-xl border border-line bg-surface p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-medium text-ink">Demo accounts &amp; sample exam files</h3>
            <div className="flex flex-wrap items-center gap-3 text-xs">
              <a
                href={LINKS.demoZip}
                download
                className="rounded-full bg-brand px-3 py-1 font-medium text-white transition hover:bg-brand-deep"
              >
                Download sample exam papers (ZIP, 4 PDFs)
              </a>
              {VIDEO_URL && (
                <a href={VIDEO_URL} target="_blank" rel="noreferrer" className="font-medium text-brand-deep underline">
                  Watch demo video
                </a>
              )}
            </div>
          </div>
          <p className="mt-2 text-xs leading-5 text-muted">
            Log in with any demo account below, or extract the sample ZIP and drag the 4 PDFs into a new workspace on the Ace account. New accounts created via Sign up automatically start on the Ace plan so you can try all features; use the Free or Cram demo accounts below to test plan limits.
          </p>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-line text-muted">
                  <th className="py-1.5 pr-3 font-medium">Plan</th>
                  <th className="py-1.5 pr-3 font-medium">Email</th>
                  <th className="py-1.5 pr-3 font-medium">Password</th>
                  <th className="py-1.5 font-medium">Workspace state</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {DEMO_ACCOUNTS.map((acc) => (
                  <tr key={acc.email}>
                    <td className="py-2 pr-3 font-medium text-ink">{acc.plan}</td>
                    <td className="py-2 pr-3">
                      <code className="rounded bg-subtle px-1.5 py-0.5 text-ink">{acc.email}</code>
                    </td>
                    <td className="py-2 pr-3">
                      <code className="rounded bg-subtle px-1.5 py-0.5 text-ink">{acc.password}</code>
                    </td>
                    <td className="py-2 text-muted">{acc.state}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Main layout: sticky left TOC on desktop + reading column */}
      <div className="flex flex-col gap-8 lg:grid lg:grid-cols-[248px_minmax(0,1fr)] lg:items-stretch lg:gap-10">
        <ManualToc steps={MANUAL} />

        <div className="flex min-w-0 flex-col gap-12">
          <ol className="flex flex-col gap-12 list-none">
            {MANUAL.map((step, i) => (
              <li key={step.id} id={step.id} data-manual-step className="scroll-mt-8">
                {/* Workspace 3-Panel Orientation right before Step 3 */}
                {step.id === "upload" && (
                  <div
                    aria-label="Workspace layout overview"
                    className="mb-10 max-w-[720px] rounded-2xl border border-line bg-subtle p-5 shadow-sm"
                  >
                    <p className="text-[11px] font-medium uppercase tracking-wider text-brand-deep">
                      Workspace orientation
                    </p>
                    <h3 className="mt-1 font-serif text-xl">Inside a course workspace</h3>
                    <p className="mt-1 text-sm leading-6 text-muted">
                      Every workspace is split into three live panels so your files, insights, and generators stay in one
                      view.
                    </p>
                    <div className="mt-4 grid gap-3 sm:grid-cols-3">
                      {WORKSPACE_PANELS.map((panel) => (
                        <div key={panel.side} className="rounded-xl border border-line bg-surface p-3.5">
                          <span
                            className={`inline-block rounded-full px-2.5 py-0.5 text-[10px] font-medium uppercase tracking-wide ${panel.tint}`}
                          >
                            {panel.side}
                          </span>
                          <p className="mt-2 text-sm font-medium text-ink">{panel.name}</p>
                          <p className="mt-1 text-xs leading-5 text-muted">{panel.summary}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex items-start gap-3">
                  <span
                    aria-hidden
                    className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent font-serif text-base text-ink tabular-nums"
                  >
                    {i + 1}
                  </span>
                  <h2 className="font-serif text-2xl leading-snug sm:text-[26px]">
                    <span className="sr-only">Step {i + 1}: </span>
                    {step.title}
                  </h2>
                </div>

                <div className="mt-3 max-w-[680px] space-y-3 sm:pl-11">
                  {step.body.map((para) => (
                    <p key={para} className="leading-7 text-ink/90">
                      {para}
                    </p>
                  ))}

                  {step.tip && (
                    <p className="rounded-xl bg-warn-bg px-4 py-3 text-sm leading-6 text-ink">
                      <strong className="text-[#8a6d00]">{step.tipLabel ?? "Tip"}:</strong> {step.tip}
                    </p>
                  )}
                </div>

                {step.spotlight && (
                  <div className="sm:pl-11">
                    <ManualSpotlight data={step.spotlight} />
                  </div>
                )}
              </li>
            ))}
          </ol>

          {/* FAQ & Troubleshooting */}
          <section id="faq" aria-label="FAQ and troubleshooting" className="scroll-mt-8 border-t border-line pt-10">
            <div className="max-w-[720px]">
              <h2 className="font-serif text-2xl sm:text-[26px]">FAQ &amp; Troubleshooting</h2>
              <p className="mt-2 text-sm leading-6 text-muted">
                Quick answers to the most common questions when uploading papers and reviewing extracted questions.
              </p>
              <div className="mt-5">
                <ManualFaq items={MANUAL_FAQS} />
              </div>
            </div>
          </section>

          {/* End-of-page CTA banner */}
          <section
            aria-label="Get started"
            className="max-w-[720px] rounded-2xl border border-line bg-subtle p-6 shadow-sm sm:p-8 print:hidden"
          >
            <h2 className="font-serif text-2xl sm:text-3xl">Ready to prep smarter?</h2>
            <p className="mt-2 max-w-[540px] text-sm leading-6 text-muted">
              Create your first course workspace, drop in a few past exam papers, and let Biesci map your topics and
              generate targeted practice sets.
            </p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link
                href="/signup"
                className="rounded-full bg-brand px-5 py-2.5 text-sm font-medium text-white transition hover:bg-brand-deep"
              >
                Create your first workspace
              </Link>
              <Link
                href="/"
                className="rounded-full border border-brand/40 bg-surface px-5 py-2.5 text-sm font-medium text-ink transition hover:border-brand hover:text-brand-deep"
              >
                Go to Home
              </Link>
            </div>
          </section>
        </div>
      </div>
    </InfoPage>
  );
}
