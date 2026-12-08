import type { Metadata } from "next";
import Link from "next/link";
import { AccountMenu } from "@/components/AccountMenu";
import { Logo } from "@/components/Logo";
import { PricingView } from "@/components/pricing/PricingView";
import { getPlans } from "@/lib/plansServer";

export const metadata: Metadata = { title: "Plans | Biesci" };

export default async function PricingPage() {
  const plans = await getPlans();
  return (
    <div className="min-h-screen">
      <header className="flex items-center justify-between px-8 py-5">
        <Link href="/" className="flex items-center gap-2">
          <Logo />
          <span className="font-serif text-[26px]">Biesci</span>
        </Link>
        <AccountMenu />
      </header>
      <PricingView plans={plans} />
    </div>
  );
}
