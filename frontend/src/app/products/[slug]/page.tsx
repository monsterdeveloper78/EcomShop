"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { formatNumberFa, formatToman } from "@/lib/format";

interface ProductDetailData {
  id: number;
  title: string;
  slug: string;
  model_code: string;
  brand: string;
  category: string;
  supply_label: string;
  selling_price_toman: number;
  owned_stock: number;
  warranty_summary: string;
  shipping_summary: string;
  color_name: string;
  rating: number;
  review_count: number;
  short_description: string;
  description: string;
  features: string[];
  specifications: { label: string; value: string }[];
}

type TabKey = "overview" | "specs" | "warranty" | "reviews";

export default function ProductDetailPage() {
  const params = useParams<{ slug: string }>();
  const [product, setProduct] = useState<ProductDetailData | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("overview");
  const [isFavorite, setIsFavorite] = useState(false);
  const [addedToCart, setAddedToCart] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!params?.slug) return;
    fetch(`/api/storefront/products/${encodeURIComponent(params.slug)}/`)
      .then((res) => {
        if (!res.ok) throw new Error("محصول مورد نظر یافت نشد");
        return res.json();
      })
      .then(setProduct)
      .catch((err) => setError(err.message));
  }, [params?.slug]);

  if (error) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12 space-y-4">
        <p className="text-red-700">{error}</p>
        <Link href="/" className="text-sm text-[var(--primary)] underline">
          بازگشت به صفحه اصلی
        </Link>
      </div>
    );
  }

  if (!product) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-12 text-sm text-[var(--text-secondary)]">
        در حال بارگذاری جزئیات محصول...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[var(--background)]">
      <header className="bg-[var(--surface)] border-b border-[var(--border)]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex items-center justify-between">
          <Link href="/" className="text-xl font-bold text-[var(--primary)]">
            نوبازار
          </Link>
          <Link
            href="/admin"
            className="text-sm px-3.5 py-1.5 rounded-xl border border-[var(--border)] hover:bg-[var(--accent-soft)]"
          >
            پنل مدیریت
          </Link>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
        {/* Breadcrumb */}
        <nav aria-label="مسیر راهنما" className="text-xs text-[var(--text-secondary)] flex items-center gap-2">
          <Link href="/" className="hover:text-[var(--primary)]">
            خانه
          </Link>
          <span>/</span>
          <span>{product.category}</span>
          <span>/</span>
          <span className="text-[var(--text-primary)] font-medium">{product.title}</span>
        </nav>

        {/* Main Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          {/* Gallery */}
          <div className="lg:col-span-5 space-y-3">
            <div className="aspect-square rounded-3xl border border-[var(--border)] bg-[var(--surface)] flex items-center justify-center text-[var(--text-secondary)]">
              گالری تصویر محصول (نمونه)
            </div>
            <div className="grid grid-cols-4 gap-3">
              {[1, 2, 3, 4].map((idx) => (
                <div
                  key={idx}
                  className="aspect-square rounded-xl border border-[var(--border)] bg-[var(--surface)] flex items-center justify-center text-xs text-[var(--text-secondary)]"
                >
                  نمای {formatNumberFa(idx)}
                </div>
              ))}
            </div>
          </div>

          {/* Info */}
          <div className="lg:col-span-4 space-y-5">
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-xs text-[var(--text-secondary)]">
                <span>برند: {product.brand}</span>
                <span>·</span>
                <span>مدل: {product.model_code}</span>
              </div>
              <h1 className="text-2xl font-bold text-[var(--text-primary)]">{product.title}</h1>
              <div className="flex items-center gap-3 text-sm">
                <span className="px-2.5 py-0.5 rounded-full bg-[var(--accent-soft)] text-[var(--primary)] font-medium">
                  ★ {formatNumberFa(product.rating)}
                </span>
                <span className="text-[var(--text-secondary)]">
                  ({formatNumberFa(product.review_count)} دیدگاه نمونه)
                </span>
              </div>
            </div>

            <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-4 space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-[var(--text-secondary)]">رنگ:</span>
                <span className="font-medium">{product.color_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--text-secondary)]">وضعیت تأمین:</span>
                <span className="font-medium text-[var(--primary)]">{product.supply_label}</span>
              </div>
            </div>

            <div className="space-y-2">
              <h2 className="text-sm font-bold text-[var(--text-primary)]">ویژگی‌های کلیدی</h2>
              <ul className="space-y-1.5 text-sm text-[var(--text-secondary)] list-disc list-inside">
                {product.features.map((feat, i) => (
                  <li key={i}>{feat}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Purchase Panel */}
          <div className="lg:col-span-3">
            <div className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-5 sticky top-24">
              <div className="space-y-1">
                <span className="text-xs text-[var(--text-secondary)]">قیمت فروش</span>
                <div className="text-2xl font-bold tabular-nums text-[var(--text-primary)]">
                  {formatToman(product.selling_price_toman)}
                </div>
              </div>

              <div className="space-y-2.5 text-xs text-[var(--text-secondary)] border-t border-b border-[var(--border)] py-4">
                <div>✓ {product.warranty_summary}</div>
                <div>✓ {product.shipping_summary}</div>
                <div>
                  ✓ موجودی انبار:{" "}
                  {product.owned_stock > 0
                    ? `${formatNumberFa(product.owned_stock)} عدد آماده ارسال`
                    : "تأمین از تأمین‌کننده مجاز"}
                </div>
              </div>

              <div className="space-y-2.5">
                <button
                  type="button"
                  onClick={async () => {
                    const res = await fetch("/api/cart/items/", {
                      method: "POST",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({ product_id: product.id, quantity: 1 }),
                    });
                    if (res.status === 401) {
                      window.location.href = "/login";
                      return;
                    }
                    if (res.ok) setAddedToCart(true);
                  }}
                  className="w-full py-3 rounded-xl bg-[var(--primary)] text-white text-sm font-medium hover:opacity-95 transition-opacity"
                >
                  {addedToCart ? "به سبد خرید اضافه شد ✓" : "افزودن به سبد خرید"}
                </button>
                <button
                  type="button"
                  onClick={() => setIsFavorite((v) => !v)}
                  className="w-full py-2.5 rounded-xl border border-[var(--border)] bg-[var(--background)] text-sm hover:bg-[var(--highlight)]/40 transition-colors"
                >
                  {isFavorite ? "حذف از علاقه‌مندی‌ها ♥" : "افزودن به علاقه‌مندی‌ها ♡"}
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Tabs */}
        <section className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6 space-y-5">
          <div className="flex flex-wrap gap-2 border-b border-[var(--border)] pb-3">
            {(
              [
                ["overview", "نمای کلی"],
                ["specs", "مشخصات فنی"],
                ["warranty", "گارانتی و اصالت"],
                ["reviews", "دیدگاه کاربران"],
              ] as [TabKey, string][]
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setActiveTab(key)}
                className={`px-4 py-2 rounded-xl text-sm font-medium transition-colors ${
                  activeTab === key
                    ? "bg-[var(--primary)] text-white"
                    : "text-[var(--text-secondary)] hover:bg-[var(--accent-soft)]"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {activeTab === "overview" && (
            <p className="text-sm text-[var(--text-primary)] leading-relaxed">
              {product.description}
            </p>
          )}

          {activeTab === "specs" && (
            <div className="divide-y divide-[var(--border)] text-sm">
              {product.specifications.map((spec, idx) => (
                <div key={idx} className="py-3 flex justify-between gap-4">
                  <span className="text-[var(--text-secondary)]">{spec.label}</span>
                  <span className="font-medium text-[var(--text-primary)]">{spec.value}</span>
                </div>
              ))}
            </div>
          )}

          {activeTab === "warranty" && (
            <p className="text-sm text-[var(--text-primary)]">{product.warranty_summary}</p>
          )}

          {activeTab === "reviews" && (
            <p className="text-sm text-[var(--text-secondary)]">
              دیدگاه‌های کاربران در فاز بعدی به حساب کاربری مشتریان متصل می‌شود.
            </p>
          )}
        </section>
      </main>
    </div>
  );
}
