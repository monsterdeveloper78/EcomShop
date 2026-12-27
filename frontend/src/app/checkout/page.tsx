"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { formatNumberFa, formatToman } from "@/lib/format";

interface CartItem {
  id: number;
  product_id: number;
  title: string;
  slug: string;
  quantity: number;
  unit_price_toman: number;
  line_total_toman: number;
}

export default function CheckoutPage() {
  const [items, setItems] = useState<CartItem[]>([]);
  const [subtotal, setSubtotal] = useState(0);
  const [quote, setQuote] = useState<{
    quote_id: number;
    shipping_toman: number;
    total_toman: number;
    expires_at: string;
  } | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [orderResult, setOrderResult] = useState<{
    order_code: string;
    total_toman: number;
    status: string;
  } | null>(null);

  function loadCart() {
    fetch("/api/cart/")
      .then(async (res) => {
        if (res.status === 401) throw new Error("لطفاً برای مشاهده سبد خرید وارد حساب خود شوید.");
        if (!res.ok) throw new Error("خطا در دریافت سبد خرید");
        return res.json();
      })
      .then((data) => {
        setError(null);
        setItems(data.items);
        setSubtotal(data.subtotal_toman);
      })
      .catch((err) => setError(err.message));
  }

  useEffect(() => {
    loadCart();
  }, []);

  async function handleRequestQuote() {
    setError(null);
    const quoteRes = await fetch("/api/checkout/quote/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ shipping_method: "standard" }),
    });
    const quoteData = await quoteRes.json();
    if (!quoteRes.ok) {
      setError(quoteData.detail || "خطا در صدور پیش‌فاکتور");
      return;
    }
    setQuote(quoteData);
  }

  async function handleConfirmCheckout() {
    if (!quote || isSubmitting) return;
    setError(null);
    setIsSubmitting(true);
    try {
      const res = await fetch("/api/checkout/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Idempotency-Key": `quote-${quote.quote_id}`,
        },
        body: JSON.stringify({
          quote_id: quote.quote_id,
          shipping_method: "standard",
          simulate_payment: true,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        if (res.status === 409) setQuote(null);
        setError(data.detail || "خطا در ثبت سفارش");
        return;
      }
      setOrderResult(data);
      setItems([]);
      setSubtotal(0);
      setQuote(null);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[var(--background)]">
      <header className="bg-[var(--surface)] border-b border-[var(--border)]">
        <div className="max-w-5xl mx-auto px-4 py-3.5 flex items-center justify-between">
          <Link href="/" className="text-xl font-bold text-[var(--primary)]">
            نوبازار
          </Link>
          <Link href="/account" className="text-sm text-[var(--text-secondary)] hover:text-[var(--primary)]">
            حساب کاربری
          </Link>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-8 space-y-6">
        <h1 className="text-2xl font-bold">سبد خرید و تسویه‌حساب</h1>

        {error && (
          <div className="rounded-2xl border border-red-300 bg-red-50 p-4 text-sm text-red-800 flex items-center justify-between">
            <span>{error}</span>
            <Link href="/login" className="underline font-medium">
              ورود به حساب
            </Link>
          </div>
        )}

        {orderResult ? (
          <div className="rounded-3xl border border-emerald-300 bg-emerald-50 p-6 space-y-3">
            <h2 className="text-lg font-bold text-emerald-900">سفارش با موفقیت ثبت شد (شبیه‌سازی توسعه)</h2>
            <p className="text-sm text-emerald-800">
              کد سفارش: <span className="font-bold tabular-nums">{orderResult.order_code}</span>
            </p>
            <p className="text-sm text-emerald-800">
              مبلغ کل: <span className="font-bold tabular-nums">{formatToman(orderResult.total_toman)}</span>
            </p>
            <Link href="/account" className="inline-block mt-2 text-sm text-[var(--primary)] underline">
              مشاهده در تاریخچه سفارش‌ها ←
            </Link>
          </div>
        ) : items.length === 0 && !error ? (
          <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-8 text-center space-y-3">
            <p className="text-sm text-[var(--text-secondary)]">سبد خرید شما خالی است.</p>
            <Link href="/" className="inline-block px-5 py-2.5 rounded-xl bg-[var(--primary)] text-white text-sm">
              بازگشت به فروشگاه
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-8 space-y-3">
              {items.map((item) => (
                <div
                  key={item.id}
                  className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-4 flex items-center justify-between gap-4"
                >
                  <div>
                    <Link href={`/products/${item.slug}`} className="font-medium hover:text-[var(--primary)]">
                      {item.title}
                    </Link>
                    <div className="text-xs text-[var(--text-secondary)] mt-1">
                      تعداد: {formatNumberFa(item.quantity)} · قیمت واحد: {formatToman(item.unit_price_toman)}
                    </div>
                  </div>
                  <div className="font-bold tabular-nums">{formatToman(item.line_total_toman)}</div>
                </div>
              ))}
            </div>

            <div className="lg:col-span-4">
              <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-4">
                <div className="flex justify-between text-sm">
                  <span className="text-[var(--text-secondary)]">جمع کالاها:</span>
                  <span className="tabular-nums">{formatToman(subtotal)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-[var(--text-secondary)]">هزینه ارسال:</span>
                  <span className="tabular-nums">{formatToman(50000)}</span>
                </div>
                <div className="border-t border-[var(--border)] pt-3 flex justify-between font-bold">
                  <span>مبلغ قابل پرداخت:</span>
                  <span className="tabular-nums text-[var(--primary)]">
                    {formatToman(subtotal + 50000)}
                  </span>
                </div>
                {!quote ? (
                  <button
                    type="button"
                    onClick={handleRequestQuote}
                    className="w-full py-3 rounded-xl bg-[var(--primary)] text-white text-sm font-medium hover:opacity-95"
                  >
                    دریافت پیش‌فاکتور رسمی
                  </button>
                ) : (
                  <div className="space-y-3">
                    <div className="rounded-xl bg-[var(--accent-soft)] p-3 text-xs text-[var(--text-primary)]">
                      پیش‌فاکتور #{formatNumberFa(quote.quote_id)} با مبلغ کل{" "}
                      <span className="font-bold">{formatToman(quote.total_toman)}</span> صادر شد.
                    </div>
                    <button
                      type="button"
                      disabled={isSubmitting}
                      onClick={handleConfirmCheckout}
                      className="w-full py-3 rounded-xl bg-[var(--primary)] text-white text-sm font-medium hover:opacity-95 disabled:opacity-50"
                    >
                      {isSubmitting ? "در حال ثبت..." : "تأیید و ثبت نهایی سفارش (شبیه‌ساز توسعه)"}
                    </button>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
