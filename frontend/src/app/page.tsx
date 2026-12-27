"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { formatToman } from "@/lib/format";

interface Category {
  id: number;
  name: string;
  slug: string;
}

interface ProductCard {
  id: number;
  title: string;
  slug: string;
  brand: string;
  category: string;
  supply_mode: string;
  supply_label: string;
  selling_price_toman: number;
  owned_stock: number;
  rating: number;
}

interface HomeData {
  brand_name: string;
  is_sample_data: boolean;
  categories: Category[];
  hero: {
    badge: string;
    title: string;
    subtitle: string;
    cta_label: string;
  };
  featured_products: ProductCard[];
  smart_choice: {
    title: string;
    description: string;
  };
}

export default function StorefrontHomePage() {
  const [data, setData] = useState<HomeData | null>(null);
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/storefront/home/")
      .then((res) => {
        if (!res.ok) throw new Error("خطا در دریافت اطلاعات فروشگاه");
        return res.json();
      })
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  const filteredProducts =
    data?.featured_products.filter((p) =>
      search.trim() ? p.title.includes(search.trim()) : true
    ) ?? [];

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="sticky top-0 z-20 bg-[var(--surface)]/95 backdrop-blur border-b border-[var(--border)]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-6">
            <Link href="/" className="text-2xl font-bold tracking-tight text-[var(--primary)]">
              نوبازار
            </Link>
            <span className="hidden sm:inline-block text-xs px-2.5 py-1 rounded-full bg-[var(--accent-soft)] text-[var(--primary)]">
              نسخه توسعه · داده نمونه
            </span>
          </div>

          <div className="flex-1 max-w-md">
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="جستجوی کالا، برند یا مدل..."
              aria-label="جستجوی کالا"
              className="w-full rounded-xl border border-[var(--border)] bg-[var(--background)] px-4 py-2 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-secondary)] focus:outline-none focus:ring-2 focus:ring-[var(--primary)]/30"
            />
          </div>

          <nav className="flex items-center gap-3 text-sm">
            <Link
              href="/admin"
              className="px-3.5 py-2 rounded-xl border border-[var(--border)] bg-[var(--surface)] hover:bg-[var(--accent-soft)] transition-colors"
            >
              پنل مدیریت
            </Link>
            <button
              type="button"
              className="px-3.5 py-2 rounded-xl border border-[var(--border)] bg-[var(--surface)] hover:bg-[var(--highlight)]/40 transition-colors"
            >
              حساب کاربری
            </button>
            <button
              type="button"
              className="px-4 py-2 rounded-xl bg-[var(--primary)] text-white font-medium hover:opacity-95 transition-opacity"
            >
              سبد خرید (۰)
            </button>
          </nav>
        </div>

        {/* Category Navigation */}
        <div className="border-t border-[var(--border)] bg-[var(--surface)]">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 py-2.5 flex items-center gap-6 overflow-x-auto text-sm text-[var(--text-secondary)]">
            <span className="font-medium text-[var(--text-primary)] whitespace-nowrap">
              دسته‌بندی‌ها:
            </span>
            {data?.categories.map((cat) => (
              <button
                key={cat.id}
                type="button"
                className="whitespace-nowrap hover:text-[var(--primary)] transition-colors"
              >
                {cat.name}
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-8 space-y-10">
        {error && (
          <div className="rounded-2xl border border-red-300 bg-red-50 p-4 text-sm text-red-800">
            {error}
          </div>
        )}

        {/* Hero Section */}
        <section className="rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6 sm:p-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-5">
            <span className="inline-block text-xs font-medium px-3 py-1 rounded-full bg-[var(--accent-soft)] text-[var(--primary)]">
              {data?.hero.badge ?? "در حال بارگذاری..."}
            </span>
            <h1 className="text-2xl sm:text-4xl font-bold leading-snug text-[var(--text-primary)]">
              {data?.hero.title ?? "فروشگاه اینترنتی نوبازار"}
            </h1>
            <p className="text-base text-[var(--text-secondary)] max-w-2xl">
              {data?.hero.subtitle}
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <a
                href="#featured-products"
                className="px-6 py-3 rounded-xl bg-[var(--primary)] text-white text-sm font-medium hover:opacity-95 transition-opacity"
              >
                {data?.hero.cta_label ?? "مشاهده محصولات"}
              </a>
              <Link
                href="/admin/products"
                className="px-6 py-3 rounded-xl border border-[var(--border)] bg-[var(--background)] text-sm font-medium hover:bg-[var(--highlight)]/50 transition-colors"
              >
                مدیریت کاتالوگ (Product Hub)
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="aspect-[4/3] rounded-2xl bg-gradient-to-br from-[var(--accent-soft)] to-[var(--highlight)] border border-[var(--border)] flex flex-col items-center justify-center p-6 text-center">
              <div className="w-20 h-20 rounded-2xl bg-[var(--surface)] border border-[var(--border)] flex items-center justify-center text-2xl font-bold text-[var(--primary)] mb-3">
                NB
              </div>
              <p className="text-sm font-medium text-[var(--text-primary)]">
                نمایشگر محصول منتخب فصل
              </p>
              <p className="text-xs text-[var(--text-secondary)] mt-1">
                تصویر نمونه توسعه · Warm Modern
              </p>
            </div>
          </div>
        </section>

        {/* Featured Products */}
        <section id="featured-products" className="space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold text-[var(--text-primary)]">محصولات منتخب</h2>
            <span className="text-xs text-[var(--text-secondary)]">
              قیمت‌ها به تومان و به‌صورت دقیق محاسبه می‌شوند
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredProducts.map((product) => (
              <Link
                key={product.id}
                href={`/products/${product.slug}`}
                className="group rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 flex flex-col justify-between hover:border-[var(--primary)]/50 transition-colors"
              >
                <div>
                  <div className="aspect-[4/3] rounded-xl bg-[var(--background)] border border-[var(--border)] mb-4 flex items-center justify-center text-sm text-[var(--text-secondary)]">
                    تصویر نمونه کالا
                  </div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="text-xs text-[var(--text-secondary)]">{product.brand}</span>
                    <span className="text-xs px-2.5 py-0.5 rounded-full bg-[var(--accent-soft)] text-[var(--primary)]">
                      {product.supply_label}
                    </span>
                  </div>
                  <h3 className="font-semibold text-base text-[var(--text-primary)] group-hover:text-[var(--primary)] transition-colors">
                    {product.title}
                  </h3>
                </div>

                <div className="mt-5 pt-4 border-t border-[var(--border)] flex items-center justify-between">
                  <span className="text-base font-bold tabular-nums text-[var(--text-primary)]">
                    {formatToman(product.selling_price_toman)}
                  </span>
                  <span className="text-xs text-[var(--primary)] font-medium">مشاهده جزئیات ←</span>
                </div>
              </Link>
            ))}
          </div>
        </section>

        {/* Smart Choice Card */}
        <section className="rounded-3xl border border-[var(--border)] bg-[var(--accent-soft)]/70 p-6 sm:p-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <h2 className="text-lg font-bold text-[var(--primary)]">
              {data?.smart_choice.title ?? "انتخاب هوشمندانه"}
            </h2>
            <p className="text-sm text-[var(--text-primary)] leading-relaxed">
              {data?.smart_choice.description}
            </p>
          </div>
          <Link
            href="/admin/products"
            className="shrink-0 px-5 py-2.5 rounded-xl bg-[var(--surface)] border border-[var(--border)] text-sm font-medium hover:bg-[var(--highlight)]/40 transition-colors"
          >
            بررسی در هاب محصول
          </Link>
        </section>
      </main>

      <footer className="border-t border-[var(--border)] bg-[var(--surface)] mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 text-xs text-[var(--text-secondary)] flex flex-wrap justify-between gap-4">
          <span>نوبازار — پلتفرم تجارت الکترونیک (داده نمونه توسعه)</span>
          <span>طراحی بر پایه سیستم بصری Warm Modern</span>
        </div>
      </footer>
    </div>
  );
}
