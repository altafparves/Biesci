import type { ReactNode } from "react";
import type { Plan, PlanId, PlanValue } from "@/lib/plans";
import { Chip } from "./ui/Chip";
import { Hairline } from "./ui/Hairline";

// Desktop shows Free, Cram, Ace; stacked layouts lead with the most popular plan.
const layout: Record<PlanId, string> = {
  free: "order-2 lg:order-1",
  cram: "order-1 lg:order-2",
  ace: "order-3",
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

// The three plan cards, shared by the landing Pricing section and /pricing. The caller supplies each CTA.
export function PlanGrid({
  plans,
  cta,
  currentPlan,
}: {
  plans: readonly Plan[];
  cta: (plan: Plan) => ReactNode;
  currentPlan?: string | null;
}) {
  const rows = Object.keys(plans[0]?.features ?? {});
  return (
    <ul className="mx-auto mt-8 grid max-w-xl gap-6 lg:mt-16 lg:max-w-none lg:grid-cols-3">
      {plans.map((plan) => (
        <li
          data-reveal={plan.popular ? "out" : "in"}
          key={plan.id}
          className={`flex flex-col items-start gap-6 rounded-[22px] bg-surface p-6 md:p-8 ${
            plan.popular ? "border-2 border-brand shadow-xl shadow-brand/15" : "border border-line"
          } ${layout[plan.id] ?? ""}`}
        >
          <div className="flex w-full items-center justify-between gap-4">
            <h3 className="font-serif text-[32px] leading-9">{plan.name}</h3>
            <div className="flex gap-2">
              {currentPlan === plan.id && (
                <Chip variant="dark" className="!px-4 !py-2">
                  Current plan
                </Chip>
              )}
              {plan.popular && <Chip className="!px-4 !py-2">Most popular</Chip>}
            </div>
          </div>
          <p className="flex items-end gap-2">
            <span className="font-serif text-[44px] leading-[48px]">{plan.price}</span>
            {plan.period && <span className="text-sm leading-5 text-muted">{plan.period}</span>}
          </p>
          <p className="text-sm leading-5 text-muted">{plan.tagline}</p>
          {cta(plan)}
          <Hairline className="w-full" />
          <dl className="flex w-full flex-col gap-3 text-sm leading-5">
            {rows.map((feature) => (
              <div key={feature} className={`flex justify-between gap-4 ${plan.features[feature] === null ? "text-disabled" : ""}`}>
                <dt>{feature}</dt>
                <dd className="text-right">
                  <Value value={plan.features[feature] ?? null} />
                </dd>
              </div>
            ))}
          </dl>
        </li>
      ))}
    </ul>
  );
}
