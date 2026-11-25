import type { Metadata } from "next";
import { listWorkspaces } from "@/lib/api";
import { TopNavbar } from "@/components/home/TopNavbar";
import { SettingsView } from "@/components/settings/SettingsView";

export const metadata: Metadata = { title: "Settings | Biesci" };

export default async function SettingsPage() {
  const workspaces = await listWorkspaces();
  return (
    <div className="min-h-screen">
      <TopNavbar />
      <SettingsView initialWorkspaces={workspaces} />
    </div>
  );
}
