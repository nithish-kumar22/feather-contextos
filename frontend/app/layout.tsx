import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ContextOS — Operational Memory Layer",
  description:
    "AI-native operational continuity infrastructure: persistent workflow intelligence across fragmented enterprise systems.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-sans antialiased">{children}</body>
    </html>
  );
}
