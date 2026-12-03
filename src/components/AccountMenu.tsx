"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { logoutUser } from "@/lib/api";
import { PlanBadge } from "@/components/PlanBadge";
import { useCurrentPlan } from "@/lib/useCurrentPlan";
import { GUEST, useSessionKey } from "@/lib/session";
import { resetWorkspaces } from "@/lib/workspaceStore";

// The user avatar with its dropdown (Settings, Log out); used on Home, Workspace and Settings.
export function AccountMenu() {
  const [open, setOpen] = useState(false);
  const router = useRouter();
  const session = useSessionKey();
  const signedIn = session !== null && session !== GUEST;
  const plan = useCurrentPlan();

  function logOut() {
    setOpen(false);
    logoutUser();
    resetWorkspaces();
    router.push("/login");
  }

  return (
    <div
      className="relative"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false);
      }}
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
    >
      <button
        type="button"
        aria-label="Account menu"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="flex h-11 w-11 items-center justify-center rounded-full bg-line text-sm"
      >
        AP
      </button>
      {open && (
        <ul className="absolute right-0 top-full z-20 mt-2 w-44 rounded-2xl bg-surface p-2 text-[15px] shadow-lg ring-1 ring-line/50">
          {plan && (
            <li>
              <Link href="/pricing" className="flex items-center justify-between rounded-xl px-3 py-2 hover:bg-bg">
                Plan
                <PlanBadge plan={plan} />
              </Link>
            </li>
          )}
          <li>
            <Link href="/settings" className="block rounded-xl px-3 py-2 hover:bg-bg">
              Settings
            </Link>
          </li>
          <li>
            {signedIn ? (
              <button type="button" onClick={logOut} className="block w-full rounded-xl px-3 py-2 text-left hover:bg-bg">
                Log out
              </button>
            ) : (
              <Link href="/login" className="block rounded-xl px-3 py-2 hover:bg-bg">
                Log in
              </Link>
            )}
          </li>
        </ul>
      )}
    </div>
  );
}
