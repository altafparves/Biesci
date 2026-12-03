import { PLAN_FEATURES, PLANS, type Plan, type PlanValue } from "@/lib/plans";
import { Button } from "./ui/Button";
import { Chip } from "./ui/Chip";
import { Hairline } from "./ui/Hairline";
import { SectionHeader } from "./ui/SectionHeader";

// Desktop shows Free, Cram, Ace; stacked layouts lead with the most popular plan.
const layout: Record<Plan["id"], string> = {
  free: "order-2 lg:order-1",
  cram: "order-1 lg:order-2",
  ace: "order-3",
};
const ctaVariant: Record<Plan["id"], "outline" | "primary-yellow" | "dark"> = {
  free: "outline",
  cram: "primary-yellow",
  ace: "dark",
};

function Value({ value }: { value: PlanValue }) {
  if (value === null) {
    return (
      <>
        <span aria-hidden>—</span>
        <span className="sr-only">Not included</span>
      </>
    );
  }
  if (value === true) {
    return (
      <>
        <span aria-hidden className="text-brand-deep">
          ✓
        </span>
        <span className="sr-only">Included</span>
      </>
    );
  }
  return value;
}

export function Pricing() {
  return (
    <section id="pricing" className="mx-auto max-w-[1440px] px-6 py-8 lg:px-12 lg:py-16">
      <Hairline />
      <SectionHeader
        eyebrow="Pricing"
        heading={
          <>
            Pick the pace that fits
            <br className="hidden md:block" /> your exam week.
          </>
        }
        className="mt-6 lg:mt-10"
      />
      <ul className="mx-auto mt-8 grid max-w-xl gap-6 lg:mt-16 lg:max-w-none lg:grid-cols-3">
        {PLANS.map((plan) => (
          <li
            data-reveal={plan.popular ? "out" : "in"}
            key={plan.id}
            className={`flex flex-col items-start gap-6 rounded-[22px] bg-surface p-6 md:p-8 ${
              plan.popular ? "border-2 border-brand shadow-xl shadow-brand/15" : "border border-line"
            } ${layout[plan.id]}`}
          >
            <div className="flex w-full items-center justify-between gap-4">
              <h3 className="font-serif text-[32px] leading-9">{plan.name}</h3>
              {plan.popular && <Chip className="!px-4 !py-2">Most popular</Chip>}
            </div>
            <p className="flex items-end gap-2">
              <span className="font-serif text-[44px] leading-[48px]">{plan.price}</span>
              {plan.period && <span className="text-sm leading-5 text-muted">{plan.period}</span>}
            </p>
            <p className="text-sm leading-5 text-muted">{plan.tagline}</p>
            <Button href="/signup" variant={ctaVariant[plan.id]}>
              {plan.cta}
            </Button>
            <Hairline className="w-full" />
            <dl className="flex w-full flex-col gap-3 text-sm leading-5">
              {PLAN_FEATURES.map((feature) => (
                <div key={feature} className={`flex justify-between gap-4 ${plan.limits[feature] === null ? "text-disabled" : ""}`}>
                  <dt>{feature}</dt>
                  <dd className="text-right">
                    <Value value={plan.limits[feature]} />
                  </dd>
                </div>
              ))}
            </dl>
          </li>
        ))}
      </ul>
    </section>
  );
}
