"use client";

import { GUEST, useSessionKey } from "@/lib/session";
import { InlineScript } from "@/components/InlineScript";

// Runs while the HTML is parsed, so a signed-in visitor never sees the landing page flash.
const MARK_SIGNED_IN = `try{if(localStorage.getItem("biesci.authToken"))document.documentElement.setAttribute("data-authed","")}catch(e){}`;

// "/" shows the landing page to visitors and Home to signed-in users.
export function HomeGate({ landing, home }: { landing: React.ReactNode; home: React.ReactNode }) {
  const session = useSessionKey();
  if (session !== null && session !== GUEST) return home;
  return (
    <>
      <InlineScript html={MARK_SIGNED_IN} />
      <div data-landing>{landing}</div>
    </>
  );
}
