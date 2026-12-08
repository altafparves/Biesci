import type { Metadata } from "next";
import { TopNavbar } from "@/components/home/TopNavbar";
import { SettingsView } from "@/components/settings/SettingsView";

export const metadata: Metadata = { title: "Settings | Biesci" };

export default function SettingsPage() {
  return (
    <div className="min-h-screen">
      <TopNavbar showSearch={false} />
      <SettingsView />
    </div>
  );
}
