import type { PlanId } from "@/lib/plans";
import { getPlans } from "@/lib/plansServer";
import { PlanGrid } from "./PlanGrid";
import { Button } from "./ui/Button";
import { Hairline } from "./ui/Hairline";
import { SectionHeader } from "./ui/SectionHeader";

const ctaVariant: Record<PlanId, "outline" | "primary-yellow" | "dark"> = {
  free: "outline",
  cram: "primary-yellow",
  ace: "dark",
};

export async function Pricing() {
  const plans = await getPlans();
  return (
    <section id="pricing" className="mx-auto max-w-[1440px] px-6 py-12 lg:px-12 lg:py-24">
      <Hairline />
      <SectionHeader
        eyebrow="Pricing"
        heading={
          <>
            Pick the pace that fits
            <br className="hidden md:block" /> your exam week.
          </>
        }
        className="mt-8 lg:mt-16"
      />
      <PlanGrid
        plans={plans}
        cta={(plan) => (
          <Button href="/signup" variant={ctaVariant[plan.id] ?? "outline"}>
            {plan.id === "free" ? "Start free" : `Choose ${plan.name}`}
          </Button>
        )}
      />
    </section>
  );
}
