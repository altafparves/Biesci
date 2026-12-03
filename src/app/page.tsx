import type { Metadata } from "next";
import { HomeGate } from "@/components/home/HomeGate";
import { TopNavbar } from "@/components/home/TopNavbar";
import { WorkspaceGrid } from "@/components/home/WorkspaceGrid";
import { Landing } from "@/components/landing/Landing";

export const metadata: Metadata = {
  title: "Biesci | Study what matters, skip the guesswork",
  description:
    "Biesci turns your scattered past exams into a searchable question bank, and shows what each lecturer asks most.",
};

export default function Page() {
  return (
    <HomeGate
      landing={<Landing />}
      home={
        <div className="min-h-screen">
          <TopNavbar />
          <WorkspaceGrid />
        </div>
      }
    />
  );
}
