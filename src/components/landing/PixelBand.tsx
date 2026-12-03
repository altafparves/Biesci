import { PixelArt } from "./PixelArt";
import { Hairline } from "./ui/Hairline";

const CAPTIONS = [
  { short: "Scattered", long: "Scattered files" },
  { short: "Tagged", long: "OCR + AI topic tagging" },
  { short: "Searchable", long: "One question bank" },
];

export function PixelBand() {
  return (
    <section aria-labelledby="band-heading" className="mx-auto max-w-[1440px] px-6 py-8 lg:px-12 lg:py-16">
      <Hairline />
      <div data-reveal="in" className="mt-4 flex flex-col gap-4 lg:mt-6 lg:flex-row lg:items-center lg:justify-between lg:gap-16">
        <h2
          id="band-heading"
          className="font-serif text-[44px] leading-[48px] tracking-[-0.015em] lg:text-[64px] lg:leading-[64px]"
        >
          From scattered
          <br />
          to searchable.
        </h2>
        <p className="max-w-[420px] text-sm leading-5 text-muted lg:text-lg lg:leading-[26px]">
          Photos, scans and PDFs from five different group chats become one question bank, tagged by topic and ready to
          search.
        </p>
      </div>

      <div data-reveal="out" className="mt-4 overflow-hidden rounded-[22px] bg-subtle lg:mt-6">
        <PixelArt cols={38} rows={30} cell={9} className="block md:hidden" />
        <PixelArt cols={84} rows={26} cell={16} className="hidden md:block" />
      </div>

      <ul data-reveal="in" className="mt-4 flex justify-between gap-4 text-[11px] leading-[14px] text-muted lg:mt-6">
        {CAPTIONS.map((caption) => (
          <li key={caption.long}>
            <span className="md:hidden">{caption.short}</span>
            <span className="hidden md:inline">{caption.long}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
