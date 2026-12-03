"use client";

import { LayersIllustration } from "./LayersIllustration";
import { Button } from "./ui/Button";
import { useLayerCycle } from "./useLayerCycle";

const STEPS = [
  { title: "Raw files", body: "Drop PDFs, JPGs, PNGs or HEIC. They are grouped by year and course." },
  { title: "OCR", body: "Questions are extracted from scans and photos, line by line." },
  {
    title: "Topics",
    body: "AI tags each question with a topic and a confidence score. Low-confidence tags wait for your review.",
  },
  { title: "Predictions", body: "Cross-year patterns become ranked topics and a countdown to your exam." },
];

// The only dark section of the page.
export function Layers() {
  const { activeIndex, setHoverIndex, sectionRef, nodeRef, spineRef } = useLayerCycle();

  return (
    <section ref={sectionRef} id="how-it-works" className="bg-night text-surface">
      <div className="mx-auto flex max-w-[1440px] flex-col gap-8 px-6 py-16 lg:flex-row lg:items-center lg:gap-16 lg:px-12 lg:py-28">
        <div data-reveal="in" className="flex flex-1 flex-col items-start gap-6 lg:max-w-[560px] lg:gap-8">
          <p className="text-[11px] leading-[14px] text-surface/60">HOW IT WORKS</p>
          <h2 className="font-serif text-[44px] leading-[48px] tracking-[-0.015em] lg:text-[64px] lg:leading-[64px]">
            Four layers between your folder and your exam.
          </h2>
          <p className="text-lg leading-[26px] text-surface/70">
            Every upload passes through the same pipeline, so each file you add makes the whole workspace smarter.
          </p>
          <ol className="w-full">
            {STEPS.map((step, i) => {
              const active = i === activeIndex;
              return (
                <li key={step.title} aria-current={active ? "step" : undefined} className="flex gap-6 border-t border-surface/10 py-5">
                  <span className={`text-sm leading-4 ${active ? "text-accent" : "text-surface/50"}`}>0{i + 1}</span>
                  <div className="flex flex-col gap-1">
                    <h3 className={`font-serif text-2xl leading-[30px] ${active ? "text-surface" : "text-surface/55"}`}>
                      {step.title}
                    </h3>
                    <p className={`text-sm leading-5 ${active ? "text-surface/80" : "text-surface/50"}`}>{step.body}</p>
                  </div>
                </li>
              );
            })}
          </ol>
          <Button href="/signup">
            Start free <span aria-hidden>→</span>
          </Button>
        </div>

        <div data-reveal="out" className="mx-auto w-full max-w-[324px] lg:max-w-[720px] lg:flex-1">
          <LayersIllustration activeIndex={activeIndex} onHover={setHoverIndex} nodeRef={nodeRef} spineRef={spineRef} />
        </div>
      </div>
    </section>
  );
}
