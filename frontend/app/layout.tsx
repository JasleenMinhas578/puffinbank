import type { Metadata } from "next";
import { Libre_Franklin, Source_Code_Pro } from "next/font/google";

import "./globals.css";

// Fonts are downloaded at build time and served from our own domain.
const franklin = Libre_Franklin({ subsets: ["latin"], variable: "--font-franklin", display: "swap" });
const sourceCode = Source_Code_Pro({ subsets: ["latin"], variable: "--font-source-code", display: "swap" });

export const metadata: Metadata = {
  title: { default: "PuffinBank", template: "%s · PuffinBank" },
  description: "A fictional demo bank where AI does real work safely. All data is synthetic.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${franklin.variable} ${sourceCode.variable}`}>
      <body>{children}</body>
    </html>
  );
}
