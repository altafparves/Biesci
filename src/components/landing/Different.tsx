import { Hairline } from "./ui/Hairline";
import { SectionHeader } from "./ui/SectionHeader";

const POINTS = [
  {
    title: "Made only for exams",
    body: "Every screen is built around past papers, topics and exam dates, not a blank chat box.",
  },
  {
    title: "Learns across years",
    body: "Patterns come from every past exam in a course, so you see what repeats, not just what one paper said.",
  },
  {
    title: "Knows your lecturer",
    body: "Each lecturer gets a profile of how they set questions: what they favour and what they skip.",
  },
  {
    title: "You stay in control",
    body: "Low-confidence tags wait for your review, so predictions rest on questions you have checked.",
  },
];

export function Different() {
  return (
    <section className="mx-auto max-w-[1440px] px-6 py-8 lg:px-12 lg:py-16">
      <Hairline />
      <SectionHeader
        eyebrow="Why Biesci is different"
        heading={
          <>
            Built for exams,
            <br /> not for everything.
          </>
        }
        className="mt-6 lg:mt-10"
      />
      <ul className="mt-8 grid gap-4 md:grid-cols-2 lg:mt-16 lg:grid-cols-4 lg:gap-6">
        {POINTS.map((point, i) => (
          <li key={point.title} data-reveal={i % 2 ? "out" : "in"} className="flex flex-col gap-4 rounded-[22px] bg-subtle p-6">
            <span className="text-sm leading-4 text-brand-deep">0{i + 1}</span>
            <h3 className="font-serif text-[32px] leading-9">{point.title}</h3>
            <p className="text-sm leading-5 text-muted">{point.body}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
