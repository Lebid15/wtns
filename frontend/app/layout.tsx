import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "WTN Platform",
  description: "Multi-tenant SaaS for digital product sales",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ar" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
