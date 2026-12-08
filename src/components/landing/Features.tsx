import { DossierIllustration } from "./illustrations/DossierIllustration";
import { HeatmapIllustration } from "./illustrations/HeatmapIllustration";
import { PracticeIllustration } from "./illustrations/PracticeIllustration";
import { PredictionIllustration } from "./illustrations/PredictionIllustration";
import { SectionHeader } from "./ui/SectionHeader";

const FEATURES = [
  {
    eyebrow: "01 — TOPIC MAP",
    title: "See what keeps coming back.",
    body: "A cross-year heatmap shows which topics every exam keeps testing, so you spend time where the marks are.",
    Illustration: HeatmapIllustration,
  },
  {
    eyebrow: "02 — LECTURER DOSSIER",
    title: "Know how your lecturer tests.",
    body: "Derivations or definitions? Long calculations or short proofs? Each lecturer gets a profile built from their past papers.",
    Illustration: DossierIllustration,
  },
  {
    eyebrow: "03 — EXAM PREDICTION",
    title: "Ranked topics, counted down.",
    body: "Topics are ranked by how likely they are to appear, with a countdown to your exam so you can plan the days you have left.",
    Illustration: PredictionIllustration,
  },
  {
    eyebrow: "04 — PRACTICE SETS",
    title: "Practise in the style they set.",
    body: "Generate questions that match your lecturer’s style, then mark each one Understood, Unsure or Not yet to track what is left.",
    Illustration: PracticeIllustration,
  },
];

export function Features() {
  return (
    <section id="product" className="mx-auto max-w-[1440px] px-6 py-8 lg:px-12 lg:py-16">
      <SectionHeader
        eyebrow="One workspace, four ways in"
        heading={
          <>
            Everything your past exams
            <br className="hidden md:block" /> were hiding.
          </>
        }
        className="pb-6 lg:pb-10"
      />
      {FEATURES.map(({ eyebrow, title, body, Illustration }, i) => {
        const textFirst = i % 2 === 0; // desktop alternates sides; mobile always leads with the picture
        return (
          <article
            key={title}
            className="flex flex-col gap-6 border-t border-line py-6 lg:flex-row lg:items-center lg:gap-16 lg:py-10"
          >
            <div data-reveal="in" className={`flex flex-1 flex-col items-start gap-4 ${textFirst ? "" : "lg:order-2"}`}>
              <p className="text-[11px] leading-[14px] text-brand-deep">{eyebrow}</p>
              <h3 className="font-serif text-[32px] leading-9 lg:text-[44px] lg:leading-[48px]">{title}</h3>
              <p className="text-base leading-6 text-muted lg:text-lg lg:leading-[26px]">{body}</p>
              <a href="#how-it-works" className="text-base leading-5 text-brand-deep hover:underline">
                Learn more <span aria-hidden>→</span>
                <span className="sr-only"> about {eyebrow.split("— ")[1].toLowerCase()}</span>
              </a>
            </div>
            <div
              data-reveal="out"
              className={`order-first min-w-0 rounded-[22px] bg-subtle p-4 md:p-8 lg:w-[640px] lg:max-w-[50%] lg:shrink-0 ${
                textFirst ? "lg:order-2" : "lg:order-1"
              }`}
            >
              <Illustration />
            </div>
          </article>
        );
      })}
    </section>
  );
}
