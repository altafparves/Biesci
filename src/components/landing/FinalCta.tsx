import { Button } from "./ui/Button";

export function FinalCta() {
  return (
    <section aria-labelledby="final-cta-heading" className="relative z-10 mx-auto max-w-[1440px] px-6 pt-8 lg:px-12 lg:pt-16">
      <div
        data-reveal="out"
        className="flex flex-col items-center gap-5 rounded-[22px] bg-brand px-6 py-10 text-center text-ink shadow-2xl shadow-night/25 lg:px-16 lg:py-16"
      >
        <h2
          id="final-cta-heading"
          className="font-serif text-[44px] leading-[48px] tracking-[-0.015em] lg:text-[64px] lg:leading-[64px]"
        >
          Your next exam starts
          <br className="hidden md:block" /> with the last one.
        </h2>
        <p className="text-lg leading-[26px]">
          Drop in your past papers and see the pattern in minutes. The Free plan needs no card.
        </p>
        <div className="flex flex-col items-center gap-4 md:flex-row">
          <Button href="/signup" variant="dark">
            Start free <span aria-hidden>→</span>
          </Button>
          <Button href="#pricing" variant="outline">
            See pricing
          </Button>
        </div>
      </div>
    </section>
  );
}
