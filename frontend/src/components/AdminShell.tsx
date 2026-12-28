"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const navItems = [
  { href: "/admin", label: "داشبورد مدیریت" },
  { href: "/admin/products", label: "هاب محصول (Product Hub)" },
  { href: "/", label: "مشاهده فروشگاه" },
];

export default function AdminShell({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  const pathname = usePathname();

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[var(--background)]">
      {/* Right-side RTL Navigation */}
      <aside className="w-full lg:w-64 shrink-0 bg-[var(--surface)] border-b lg:border-b-0 lg:border-l border-[var(--border)] p-5 flex flex-col justify-between">
        <div className="space-y-6">
          <div>
            <Link href="/" className="text-xl font-bold text-[var(--primary)]">
              نوبازار
            </Link>
            <p className="text-xs text-[var(--text-secondary)] mt-1">کنسول مدیریت یکپارچه</p>
          </div>

          <nav className="space-y-1.5" aria-label="منوی مدیریت">
            {navItems.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`block px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                    active
                      ? "bg-[var(--primary)] text-white"
                      : "text-[var(--text-primary)] hover:bg-[var(--accent-soft)]"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="hidden lg:block rounded-2xl bg-[var(--accent-soft)]/70 p-3.5 text-xs text-[var(--text-secondary)]">
          حالت توسعه · داده‌های نمونه
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="bg-[var(--surface)] border-b border-[var(--border)] px-6 py-3.5 flex flex-wrap items-center justify-between gap-4">
          <h1 className="text-lg font-bold text-[var(--text-primary)]">{title}</h1>
          <div className="flex items-center gap-4 text-xs">
            <span className="px-3 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200">
              وضعیت همگام‌سازی: پایدار
            </span>
            <span className="px-3 py-1 rounded-full bg-[var(--accent-soft)] text-[var(--primary)]">
              اعلان‌ها (۲)
            </span>
            <span className="font-medium text-[var(--text-primary)]">مدیر سیستم</span>
          </div>
        </header>

        <main className="flex-1 p-6 max-w-7xl w-full mx-auto space-y-6">{children}</main>
      </div>
    </div>
  );
}
