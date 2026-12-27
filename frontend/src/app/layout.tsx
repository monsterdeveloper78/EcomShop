import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "نوبازار | فروشگاه هوشمند و پلتفرم تجارت الکترونیک",
  description: "پلتفرم تجارت الکترونیک فارسی‌زبان با تأمین ترکیبی انبار و تأمین‌کنندگان مجاز",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fa" dir="rtl">
      <body className="min-h-screen antialiased bg-[var(--background)] text-[var(--text-primary)]">
        {children}
      </body>
    </html>
  );
}
