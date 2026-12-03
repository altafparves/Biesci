import { Different } from "./Different";
import { Features } from "./Features";
import { FinalCta } from "./FinalCta";
import { Footer } from "./Footer";
import { Hero } from "./Hero";
import { Layers } from "./Layers";
import { Navbar } from "./Navbar";
import { Reveal } from "./Reveal";
import { PixelBand } from "./PixelBand";
import { Pricing } from "./Pricing";

// The public page shown at "/" to visitors who are not signed in.
export function Landing() {
  return (
    <div className="overflow-x-clip bg-page text-ink">
      <Reveal />
      <Navbar />
      <main>
        <Hero />
        <PixelBand />
        <Features />
        <Layers />
        <Different />
        <Pricing />
        {/* One gradient runs behind the CTA card and the footer, like a rising horizon. */}
        <div className="relative">
          <div
            aria-hidden
            className="absolute inset-0 bg-[linear-gradient(to_bottom,var(--page)_0%,var(--tint-200)_14%,var(--brand-deep)_36%,var(--night)_100%)] lg:bg-[linear-gradient(to_bottom,var(--page)_0%,var(--tint-200)_28%,var(--brand-deep)_52%,var(--night)_100%)]"
          />
          <FinalCta />
          <Footer />
        </div>
      </main>
    </div>
  );
}
