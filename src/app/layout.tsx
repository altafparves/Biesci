import type { Metadata } from "next";
import { DM_Mono, Instrument_Sans, Instrument_Serif } from "next/font/google";
import { UpgradeToast } from "@/components/UpgradeToast";
import "./globals.css";

const sans = Instrument_Sans({
  variable: "--font-instrument-sans",
  subsets: ["latin"],
});

const serif = Instrument_Serif({
  variable: "--font-instrument-serif",
  subsets: ["latin"],
  weight: "400",
});

// Used for one word of the landing headline.
const mono = DM_Mono({
  variable: "--font-dm-mono",
  subsets: ["latin"],
  weight: "400",
});

export const metadata: Metadata = {
  title: "Biesci",
  description: "Turn past exam files into a searchable, AI-tagged question bank.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${sans.variable} ${serif.variable} ${mono.variable} h-full antialiased`}
      suppressHydrationWarning // data-authed is set before React loads
    >
      <body className="min-h-full">
        {children}
        <UpgradeToast />
      </body>
    </html>
  );
}
