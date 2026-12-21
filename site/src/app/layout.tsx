import type { Metadata } from "next";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import { SITE_TITLE } from "@/lib/config";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: `${SITE_TITLE}: what NGOs put on the first screen`, template: `%s | ${SITE_TITLE}` },
  description:
    "NGO homepages side by side, all captured on one day. AI models noted what each one shows and where on the page it sits.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${GeistSans.variable} ${GeistMono.variable}`}>
      <body className="grain min-h-[100dvh] bg-bg text-ink">{children}</body>
    </html>
  );
}
