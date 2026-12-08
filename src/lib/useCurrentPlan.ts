"use client";

import { useEffect, useState } from "react";
import { getCurrentUser } from "./api";
import { GUEST, useSessionKey } from "./session";

// The signed-in user's plan id ("free" | "cram" | "ace"), or null for guests and while loading.
export function useCurrentPlan(): string | null {
  const session = useSessionKey();
  const [loaded, setLoaded] = useState<{ session: string; plan: string } | null>(null);

  useEffect(() => {
    if (session === null || session === GUEST) return;
    let cancelled = false;
    getCurrentUser().then(
      (user) => {
        if (!cancelled) setLoaded({ session, plan: user.plan });
      },
      () => {},
    );
    return () => {
      cancelled = true;
    };
  }, [session]);

  return loaded && loaded.session === session ? loaded.plan : null;
}
