"use client";

import Link from "next/link";
import { PlanGrid } from "@/components/landing/PlanGrid";
import type { Plan } from "@/lib/plans";
import { GUEST, useSessionKey } from "@/lib/session";
import { useCurrentPlan } from "@/lib/useCurrentPlan";

export function PricingView({ plans }: { plans: readonly Plan[] }) {
  const session = useSessionKey();
  const signedIn = session !== null && session !== GUEST;
  const current = useCurrentPlan();

  return (
    <main className="mx-auto max-w-[1100px] px-6 pb-20 pt-4 lg:px-8">
      <h1 className="text-center font-serif text-[40px] leading-tight">Plans</h1>
      <p className="mx-auto mt-2 max-w-xl text-center text-[15px] text-muted">
        Pick the pace that fits your exam week. Limits are enforced by the server and shown here exactly as they apply.
      </p>
      <PlanGrid
        plans={plans}
        currentPlan={current}
        cta={(plan) =>
          current === plan.id ? (
            <span className="inline-flex items-center justify-center rounded-full border border-line px-6 py-3 text-base leading-5 text-muted">
              Current plan
            </span>
          ) : signedIn ? (
            <span className="text-sm leading-5 text-muted">Contact us to switch to {plan.name}.</span>
          ) : (
            <Link
              href="/signup"
              className="inline-flex items-center justify-center rounded-full border border-line px-6 py-3 text-base leading-5 hover:opacity-85"
            >
              {plan.id === "free" ? "Start free" : "Sign up to try"}
            </Link>
          )
        }
      />
    </main>
  );
}
