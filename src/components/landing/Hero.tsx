import { Button } from "./ui/Button";
import { Chip } from "./ui/Chip";
import { PaperCard } from "./ui/PaperCard";

// Sample content only: generic course and lecturer names.
const PDF = { eyebrow: "MIDTERM 2022 · PDF", title: "Signals & Systems", body: "12 questions extracted" };
const TOPIC = { eyebrow: "TOPIC MAP", title: "Fourier Transform", body: "Asked in 4 of 5 past exams" };
const DOSSIER = {
  eyebrow: "LECTURER DOSSIER",
  title: "Dr. Sample Lecturer",
  body: "Favours derivations over definitions",
};
const PREDICTION = { eyebrow: "EXAM PREDICTION", title: "State Space", body: "Likely this semester" };

const chipShadow = "shadow-lg shadow-night/15 !px-4 !py-2 !text-sm";

export function Hero() {
  return (
    <section aria-labelledby="hero-heading" className="relative mx-auto max-w-[1440px] px-6 py-6 xl:h-[680px] xl:py-0">
      {/* Below xl there is no room beside the headline, so two cards sit above it. */}
      <div aria-hidden className="relative mx-auto mb-6 h-[190px] max-w-[342px] xl:hidden">
        <PaperCard {...PDF} rotation={6} className="absolute left-0 top-4 h-[168px] w-[46%]" />
        <PaperCard {...TOPIC} rotation={-5} delay={-3} className="absolute right-0 top-4 h-[168px] w-[46%]" />
        <Chip className="absolute left-[35%] top-0 -rotate-[4deg]">92%</Chip>
      </div>

      <div aria-hidden className="pointer-events-none absolute inset-0 hidden xl:block">
        <PaperCard {...PDF} rotation={6} className="absolute left-[3.9%] top-[142px] w-60" />
        <PaperCard {...TOPIC} rotation={-5} delay={-1.5} className="absolute left-[79.3%] top-[99px] w-60" />
        <PaperCard {...DOSSIER} rotation={-4} delay={-3} className="absolute left-[8%] top-[461px] w-60" />
        <PaperCard {...PREDICTION} rotation={4} delay={-4.5} className="absolute left-[77.4%] top-[478px] w-60" />
        <Chip className={`absolute left-[90.3%] top-[90px] -rotate-6 ${chipShadow}`}>92%</Chip>
        <Chip className={`absolute left-[18.5%] top-[430px] rotate-[8deg] ${chipShadow}`}>Needs review</Chip>
        <Chip variant="dark" className={`absolute left-[85.3%] top-[640px] rotate-3 ${chipShadow}`}>
          Exam in 6 days
        </Chip>
      </div>

      <div data-reveal="out" className="relative flex flex-col items-center gap-6 text-center xl:pt-[190px]">
        <Chip variant="subtle">Exam season mode</Chip>
        <h1
          id="hero-heading"
          className="font-serif text-[44px] leading-[48px] tracking-[-0.015em] md:text-[64px] md:leading-[64px]"
        >
          Study what <span className="font-dm text-[0.82em] text-brand-deep">matters</span>.
          <br />
          Skip the guesswork.
        </h1>
        <p className="max-w-[560px] text-sm leading-5 text-muted md:text-lg md:leading-[26px]">
          Biesci turns your scattered past exams into a searchable question bank, and shows what each lecturer asks
          most.
        </p>
        <div className="flex flex-col items-center gap-4 md:flex-row">
          <Button href="/signup" variant="dark">
            Start free <span aria-hidden>→</span>
          </Button>
          <Button href="#how-it-works" variant="outline">
            See demo
          </Button>
        </div>
      </div>
    </section>
  );
}
