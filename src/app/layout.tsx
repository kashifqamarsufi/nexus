import type { Metadata } from "next";
import "./globals.css";
import { Toaster } from "@/components/ui/toaster";

export const metadata: Metadata = {
  title: "NEXUS - Logistics Intelligence Platform",
  description: "Last-mile delivery dashboard for driver availability, order dispatch and estimated travel times.",
  keywords: ["NEXUS", "Logistics", "Delivery", "AI", "Dispatch", "Last-mile", "Riyadh", "Saudi Arabia"],
  authors: [{ name: "NEXUS Team" }],
  icons: {
    icon: "/logo.svg",
  },
  openGraph: {
    title: "NEXUS - Logistics Intelligence Platform",
    description: "Last-mile delivery dispatch dashboard",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body
        className="antialiased bg-slate-900 text-white"
      >
        {children}
        <Toaster />
      </body>
    </html>
  );
}
