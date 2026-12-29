import type { Metadata, Viewport } from "next";
import { JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-plus-jakarta",
  weight: ["400", "500", "600", "700", "800"],
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains-mono",
  weight: ["400", "500", "600", "700"],
});

export const metadata: Metadata = {
  title: "CanaryVault — Two-Way Banking Security & Self-Defending Data Platform",
  description:
    "Protect everyday people from UPI scams, fake bank calls, and data leaks while arming banks with self-defending Canary honeytokens and real-time tripwire lockdowns.",
  manifest: "/manifest.json",
  icons: {
    icon: "/icons/canary-shield.svg",
    apple: "/icons/canary-shield.svg",
  },
};

export const viewport: Viewport = {
  themeColor: "#070B14",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body
        className={`${plusJakarta.variable} ${jetbrainsMono.variable} obsidian-canvas min-h-screen text-slate-100 antialiased`}
      >
        {children}
      </body>
    </html>
  );
}
