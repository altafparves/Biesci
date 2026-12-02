// A script that runs while the server HTML is parsed. See the Next.js guide
// "preventing flash before hydration"; the type swap avoids React's warning on the client.
export function InlineScript({ html }: { html: string }) {
  return (
    <script
      type={typeof window === "undefined" ? "text/javascript" : "text/plain"}
      suppressHydrationWarning
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
