"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { formatToman } from "@/lib/format";

interface OrderSummary {
  order_code: string;
  status: string;
  status_label: string;
  total_toman: number;
  created_at: string;
}

export default function AccountPage() {
  const [user, setUser] = useState<{ phone_number: string; full_name: string; role: string } | null>(null);
  const [orders, setOrders] = useState<OrderSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([fetch("/api/auth/me/"), fetch("/api/orders/")])
      .then(async ([meRes, ordRes]) => {
        if (meRes.status === 401) throw new Error("لطفاً ابتدا وارد حساب کاربری خود شوید.");
        if (!meRes.ok || !ordRes.ok) throw new Error("خطا در دریافت اطلاعات حساب");
        return [await meRes.json(), await ordRes.json()];
      })
      .then(([meData, ordData]) => {
        setUser(meData);
        setOrders(ordData.orders);
      })
      .catch((err) => setError(err.message));
  }, []);

  return (
    <div className="min-h-screen bg-[var(--background)]">
      <header className="bg-[var(--surface)] border-b border-[var(--border)]">
        <div className="max-w-5xl mx-auto px-4 py-3.5 flex items-center justify-between">
          <Link href="/" className="text-xl font-bold text-[var(--primary)]">
            نوبازار
          </Link>
          <Link href="/checkout" className="text-sm text-[var(--primary)] font-medium">
            سبد خرید
          </Link>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-8 space-y-6">
        <h1 className="text-2xl font-bold">حساب کاربری</h1>

        {error && (
          <div className="rounded-2xl border border-red-300 bg-red-50 p-4 text-sm text-red-800 flex justify-between">
            <span>{error}</span>
            <Link href="/login" className="underline font-medium">
              ورود به حساب
            </Link>
          </div>
        )}

        {user && (
          <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 text-sm space-y-1">
            <div>شماره موبایل: <span className="font-bold tabular-nums">{user.phone_number}</span></div>
            <div>نام: <span className="font-medium">{user.full_name || "ثبت نشده"}</span></div>
          </div>
        )}

        <section className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-4">
          <h2 className="font-bold text-base">سفارش‌های من</h2>
          {orders.length === 0 ? (
            <p className="text-sm text-[var(--text-secondary)]">هنوز سفارشی ثبت نکرده‌اید.</p>
          ) : (
            <div className="divide-y divide-[var(--border)] text-sm">
              {orders.map((ord) => (
                <div key={ord.order_code} className="py-3 flex items-center justify-between">
                  <div>
                    <div className="font-bold tabular-nums">{ord.order_code}</div>
                    <div className="text-xs text-[var(--text-secondary)]">{ord.status_label}</div>
                  </div>
                  <div className="font-bold tabular-nums">{formatToman(ord.total_toman)}</div>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
