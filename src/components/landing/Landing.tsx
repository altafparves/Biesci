import { Different } from "./Different";
import { Features } from "./Features";
import { FinalCta } from "./FinalCta";
import { Footer } from "./Footer";
import { Hero } from "./Hero";
import { Layers } from "./Layers";
import { Navbar } from "./Navbar";
import { PixelBand } from "./PixelBand";
import { Pricing } from "./Pricing";

// The public page shown at "/" to visitors who are not signed in.
export function Landing() {
  return (
    <div className="overflow-x-clip bg-page text-ink">
      <Navbar />
      <main>
        <Hero />
        <PixelBand />
        <Features />
        <Layers />
        <Different />
        <Pricing />
        <FinalCta />
      </main>
      <Footer />
    </div>
  );
}
