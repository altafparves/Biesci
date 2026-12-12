import type { Metadata } from "next";
import { InfoPage } from "@/components/site/InfoPage";
import { DEMO, LINKS } from "@/content/site";
import { MANUAL } from "@/content/manual";

export const metadata: Metadata = { title: "Manual | Biesci" };

export default function ManualPage() {
  return (
    <InfoPage
      title="How to use Biesci"
      intro={`A short guide from first login to your first practice set. The website is at ${LINKS.frontend.replace("https://", "")}.`}
    >
      <section aria-label="Quick start" className="rounded-2xl border border-line bg-subtle p-6">
        <h2 className="font-serif text-2xl">Quick start</h2>
        <p className="mt-2 leading-6">
          Sign up, create a workspace, drop in your old exam papers, confirm any low-confidence tags, set the lecturer, then open the
          Topic Map and generate a practice set.
        </p>
        {DEMO && (
          <p className="mt-3 text-sm">
            Demo account: <code>{DEMO.email}</code> / <code>{DEMO.password}</code>
          </p>
        )}
      </section>

      <nav aria-label="Manual contents" className="print:hidden">
        <h2 className="font-serif text-2xl">Contents</h2>
        <ol className="mt-3 list-decimal space-y-1 pl-6">
          {MANUAL.map((step) => (
            <li key={step.id}>
              <a href={`#${step.id}`} className="text-brand-deep underline">
                {step.title}
              </a>
            </li>
          ))}
        </ol>
      </nav>

      <ol className="flex flex-col gap-8">
        {MANUAL.map((step, i) => (
          <li key={step.id} id={step.id} data-manual-step className="scroll-mt-6">
            <h2 className="font-serif text-2xl">
              <span className="mr-2 text-brand-deep">{i + 1}.</span>
              {step.title}
            </h2>
            {step.body.map((para) => (
              <p key={para} className="mt-3 max-w-[680px] leading-7">
                {para}
              </p>
            ))}
            {step.tip && (
              <p className="mt-3 max-w-[680px] rounded-xl bg-warn-bg px-4 py-3 text-sm">
                <strong>Tip:</strong> {step.tip}
              </p>
            )}
          </li>
        ))}
      </ol>
    </InfoPage>
  );
}
