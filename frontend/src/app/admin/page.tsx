"use client";

import { useEffect, useState } from "react";
import AdminShell from "@/components/AdminShell";
import { formatNumberFa, formatToman } from "@/lib/format";

interface DashboardData {
  kpis: {
    online_users: number;
    sales_toman: number | null;
    profit_toman: number | null;
    orders_count: number;
  };
  weekly_sales: { day: string; sales_toman: number }[];
  attention_items: { id: string; title: string; severity: string }[];
  recent_orders: {
    order_code: string;
    customer: string;
    total_toman: number;
    status: string;
  }[];
  suppliers: {
    id: number;
    name: string;
    code: string;
    sync_status: string;
    reliability_score: number;
    is_active: boolean;
  }[];
}

export default function AdminDashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/admin/dashboard/")
      .then(async (res) => {
        if (res.status === 401) throw new Error("لطفاً ابتدا وارد حساب کاربری مدیریتی خود شوید.");
        if (res.status === 403) throw new Error("شما مجوز دسترسی به داشبورد مدیریت را ندارید.");
        if (!res.ok) throw new Error("خطای سرور در دریافت اطلاعات داشبورد.");
        return res.json();
      })
      .then((json) => {
        setError(null);
        setData(json);
      })
      .catch((err) => {
        setData(null);
        setError(err.message);
      });
  }, []);

  const maxSale = Math.max(
    ...(data?.weekly_sales.map((d) => d.sales_toman) ?? [1]),
    1
  );

  return (
    <AdminShell title="داشبورد مدیریت">
      {error && (
        <div className="rounded-2xl border border-red-300 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </div>
      )}
      {/* KPI Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            label: "کاربران آنلاین (نمونه)",
            value: data ? formatNumberFa(data.kpis.online_users) : "—",
          },
          {
            label: "فروش کل (نمونه)",
            value: data
              ? data.kpis.sales_toman !== null
                ? formatToman(data.kpis.sales_toman)
                : "محرمانه / فاقد مجوز"
              : "—",
          },
          {
            label: "سود ناخالص (نمونه)",
            value: data
              ? data.kpis.profit_toman !== null
                ? formatToman(data.kpis.profit_toman)
                : "محرمانه / فاقد مجوز"
              : "—",
          },
          {
            label: "سفارش‌های ثبت‌شده (نمونه)",
            value: data ? formatNumberFa(data.kpis.orders_count) : "—",
          },
        ].map((kpi, idx) => (
          <div
            key={idx}
            className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-2"
          >
            <div className="text-xs text-[var(--text-secondary)]">{kpi.label}</div>
            <div className="text-xl font-bold tabular-nums text-[var(--text-primary)]">
              {kpi.value}
            </div>
          </div>
        ))}
      </section>

      {/* Chart + Attention */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-base">نمودار فروش هفتگی (نمونه)</h2>
            <span className="text-xs text-[var(--text-secondary)]">واحد: تومان</span>
          </div>
          <div className="h-52 flex items-end gap-3 pt-4">
            {data?.weekly_sales.map((item) => {
              const heightPct = Math.round((item.sales_toman / maxSale) * 100);
              return (
                <div key={item.day} className="flex-1 flex flex-col items-center gap-2 h-full justify-end">
                  <div
                    className="w-full max-w-[44px] rounded-t-xl bg-[var(--primary)]/85 hover:bg-[var(--primary)] transition-colors"
                    style={{ height: `${heightPct}%` }}
                    title={formatToman(item.sales_toman)}
                  />
                  <span className="text-xs text-[var(--text-secondary)]">{item.day}</span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="lg:col-span-4 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-4">
          <h2 className="font-bold text-base">موارد نیازمند توجه</h2>
          <div className="space-y-3">
            {data?.attention_items.map((item) => (
              <div
                key={item.id}
                className="rounded-xl border border-[var(--border)] bg-[var(--accent-soft)]/60 p-3.5 text-sm text-[var(--text-primary)]"
              >
                {item.title}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Recent Orders + Supplier Sync */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-4">
          <h2 className="font-bold text-base">سفارش‌های اخیر (نمونه)</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-right">
              <thead>
                <tr className="border-b border-[var(--border)] text-[var(--text-secondary)] text-xs">
                  <th className="py-2.5">کد سفارش</th>
                  <th className="py-2.5">مشتری</th>
                  <th className="py-2.5">مبلغ</th>
                  <th className="py-2.5">وضعیت</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {data?.recent_orders.map((ord) => (
                  <tr key={ord.order_code}>
                    <td className="py-3 font-medium tabular-nums">{ord.order_code}</td>
                    <td className="py-3">{ord.customer}</td>
                    <td className="py-3 tabular-nums">{formatToman(ord.total_toman)}</td>
                    <td className="py-3">
                      <span className="px-2.5 py-0.5 rounded-full text-xs bg-[var(--accent-soft)] text-[var(--primary)]">
                        {ord.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="lg:col-span-5 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-4">
          <h2 className="font-bold text-base">وضعیت همگام‌سازی تأمین‌کنندگان</h2>
          <div className="space-y-3">
            {data?.suppliers.map((sup) => (
              <div
                key={sup.id}
                className="rounded-xl border border-[var(--border)] p-3.5 flex items-center justify-between text-sm"
              >
                <div>
                  <div className="font-medium">{sup.name}</div>
                  <div className="text-xs text-[var(--text-secondary)]">
                    امتیاز اطمینان: {formatNumberFa(sup.reliability_score)}٪
                  </div>
                </div>
                <span className="text-xs px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200">
                  {sup.sync_status === "healthy" ? "متصل و سالم" : sup.sync_status}
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>
    </AdminShell>
  );
}
