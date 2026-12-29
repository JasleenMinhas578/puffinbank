import type { Metadata } from "next";
import { Bricolage_Grotesque, Hanken_Grotesk, Source_Code_Pro } from "next/font/google";

import "./globals.css";

// Fonts are downloaded at build time and served from our own domain.
const bricolage = Bricolage_Grotesque({ subsets: ["latin"], variable: "--font-bricolage", display: "swap" });
const hanken = Hanken_Grotesk({ subsets: ["latin"], variable: "--font-hanken", display: "swap" });
const sourceCode = Source_Code_Pro({ subsets: ["latin"], variable: "--font-source-code", display: "swap" });

export const metadata: Metadata = {
  metadataBase: new URL("https://puffinbank.vercel.app"),
  title: { default: "PuffinBank", template: "%s · PuffinBank" },
  description: "A simulated bank with an AI assistant that checks balances, freezes cards and answers from the bank's own documents. Every transfer is scored for fraud.",
  openGraph: { title: "PuffinBank", description: "A simulated bank with an AI assistant.", type: "website", siteName: "PuffinBank" },
  twitter: { card: "summary_large_image" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  // Browser extensions (read-aloud tools, password managers) add attributes to the html tag before
  // React loads. suppressHydrationWarning ignores those on this one element only, not its children.
  return (
    <html lang="en" className={`${bricolage.variable} ${hanken.variable} ${sourceCode.variable}`} suppressHydrationWarning>
      <body>
        <a href="#main" className="skiplink">Skip to the main content</a>
        {children}
      </body>
    </html>
  );
}
