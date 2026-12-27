"use client";

import { useCallback, useEffect, useState } from "react";
import AdminShell from "@/components/AdminShell";
import { formatNumberFa, formatToman } from "@/lib/format";

interface SupplierOfferItem {
  id: number;
  supplier_name: string;
  supplier_sku: string | null;
  acquisition_cost_toman: number | null;
  stock_estimate: number;
  delivery_days: number;
  warranty_text: string;
  freshness_status: string;
  is_selected: boolean;
}

interface HubProduct {
  id: number;
  title: string;
  slug: string;
  model_code: string;
  brand: string;
  supply_label: string;
  status: string;
  status_label: string;
  base_cost_toman: number | null;
  selling_price_toman: number;
  proposed_selling_price_toman: number | null;
  profit_rule_label: string | null;
  supplier_offers: SupplierOfferItem[];
}

interface HubData {
  permissions?: {
    can_view_costs: boolean;
    can_publish: boolean;
  };
  counts: {
    products: number;
    matches: number;
    unpublished: number;
    active_sources: number;
  };
  products: HubProduct[];
}

export default function ProductHubPage() {
  const [data, setData] = useState<HubData | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [publishMessage, setPublishMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadHub = useCallback(() => {
    const params = new URLSearchParams();
    if (search.trim()) params.set("q", search.trim());
    if (statusFilter) params.set("status", statusFilter);
    fetch(`/api/admin/products/?${params.toString()}`)
      .then(async (res) => {
        if (res.status === 401) throw new Error("لطفاً ابتدا وارد حساب کاربری مدیریتی خود شوید.");
        if (res.status === 403) throw new Error("شما مجوز دسترسی به هاب محصول را ندارید.");
        if (!res.ok) throw new Error("خطای سرور در دریافت اطلاعات هاب محصول.");
        return res.json();
      })
      .then((json: HubData) => {
        setError(null);
        setData(json);
        if (json.products.length > 0 && !selectedId) {
          setSelectedId(json.products[0].id);
        }
      })
      .catch((err) => {
        setData(null);
        setError(err.message);
      });
  }, [search, statusFilter, selectedId]);

  useEffect(() => {
    loadHub();
  }, [loadHub]);

  const selectedProduct =
    data?.products.find((p) => p.id === selectedId) ?? data?.products[0] ?? null;

  async function handlePublish(product: HubProduct) {
    setPublishMessage(null);
    const res = await fetch(`/api/admin/products/${product.id}/publish/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        selling_price_toman: product.proposed_selling_price_toman,
      }),
    });
    if (res.ok) {
      setPublishMessage(`محصول «${product.title}» با موفقیت منتشر شد.`);
      loadHub();
    } else {
      const err = await res.json();
      setPublishMessage(err.detail || "خطا در انتشار محصول");
    }
  }

  return (
    <AdminShell title="هاب محصول (Product Hub)">
      {error && (
        <div className="rounded-2xl border border-red-300 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </div>
      )}
      {/* Counts */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "کل محصولات", value: data?.counts.products ?? 0 },
          { label: "تطبیق‌های تأمین‌کننده", value: data?.counts.matches ?? 0 },
          { label: "منتشرنشده", value: data?.counts.unpublished ?? 0 },
          { label: "منابع فعال", value: data?.counts.active_sources ?? 0 },
        ].map((c, idx) => (
          <div
            key={idx}
            className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-4"
          >
            <div className="text-xs text-[var(--text-secondary)]">{c.label}</div>
            <div className="text-xl font-bold tabular-nums mt-1">{formatNumberFa(c.value)}</div>
          </div>
        ))}
      </section>

      {/* Controls */}
      <section className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 flex-1">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="جستجو در نام یا کد مدل..."
            className="w-full sm:w-64 rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 py-2 text-sm"
          />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="فیلتر وضعیت"
            className="rounded-xl border border-[var(--border)] bg-[var(--background)] px-3 py-2 text-sm"
          >
            <option value="">همه وضعیت‌ها</option>
            <option value="published">منتشر شده</option>
            <option value="draft">پیش‌نویس</option>
          </select>
        </div>

        <div className="flex items-center gap-2 text-sm">
          <button
            type="button"
            className="px-4 py-2 rounded-xl border border-[var(--border)] bg-[var(--background)] hover:bg-[var(--highlight)]/50"
          >
            درون‌ریزی فایل
          </button>
          <button
            type="button"
            onClick={loadHub}
            className="px-4 py-2 rounded-xl bg-[var(--primary)] text-white hover:opacity-95"
          >
            همگام‌سازی
          </button>
        </div>
      </section>

      {publishMessage && (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--accent-soft)] px-4 py-3 text-sm text-[var(--text-primary)]">
          {publishMessage}
        </div>
      )}

      {/* Table + Detail Panel */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 overflow-x-auto">
          <table className="w-full text-sm text-right">
            <thead>
              <tr className="border-b border-[var(--border)] text-xs text-[var(--text-secondary)]">
                <th className="py-2.5">نام محصول</th>
                <th className="py-2.5">نوع تأمین</th>
                <th className="py-2.5">قیمت تمام‌شده</th>
                <th className="py-2.5">وضعیت</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {data?.products.map((p) => {
                const isSelected = selectedProduct?.id === p.id;
                return (
                  <tr
                    key={p.id}
                    onClick={() => setSelectedId(p.id)}
                    className={`cursor-pointer transition-colors ${
                      isSelected ? "bg-[var(--accent-soft)]/60" : "hover:bg-[var(--background)]"
                    }`}
                  >
                    <td className="py-3 font-medium">{p.title}</td>
                    <td className="py-3 text-xs text-[var(--text-secondary)]">{p.supply_label}</td>
                    <td className="py-3 tabular-nums">
                      {p.base_cost_toman !== null ? formatToman(p.base_cost_toman) : "محرمانه"}
                    </td>
                    <td className="py-3">
                      <span className="px-2.5 py-0.5 rounded-full text-xs bg-[var(--background)] border border-[var(--border)]">
                        {p.status_label}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Selected Product Detail Panel */}
        <div className="lg:col-span-5 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 space-y-5">
          {selectedProduct ? (
            <>
              <div>
                <span className="text-xs text-[var(--text-secondary)]">
                  {selectedProduct.brand} · {selectedProduct.model_code}
                </span>
                <h2 className="text-base font-bold mt-1">{selectedProduct.title}</h2>
              </div>

              <div className="space-y-2.5">
                <h3 className="text-xs font-bold text-[var(--text-secondary)]">
                  پیشنهادهای تأمین‌کنندگان
                </h3>
                {selectedProduct.supplier_offers.length === 0 ? (
                  <p className="text-xs text-[var(--text-secondary)]">
                    تأمین از انبار اختصاصی (بدون پیشنهاد خارجی)
                  </p>
                ) : (
                  selectedProduct.supplier_offers.map((offer) => (
                    <div
                      key={offer.id}
                      className="rounded-xl border border-[var(--border)] p-3 text-xs space-y-1 bg-[var(--background)]"
                    >
                      <div className="flex justify-between font-medium">
                        <span>{offer.supplier_name}</span>
                        <span className="tabular-nums">
                          {offer.acquisition_cost_toman !== null
                            ? formatToman(offer.acquisition_cost_toman)
                            : "محرمانه"}
                        </span>
                      </div>
                      <div className="text-[var(--text-secondary)] flex justify-between">
                        <span>تحویل: {formatNumberFa(offer.delivery_days)} روز</span>
                        <span>موجودی تخمینی: {formatNumberFa(offer.stock_estimate)}</span>
                      </div>
                    </div>
                  ))
                )}
              </div>

              <div className="rounded-xl bg-[var(--accent-soft)]/70 border border-[var(--border)] p-4 space-y-2 text-sm">
                <div className="flex justify-between text-xs text-[var(--text-secondary)]">
                  <span>قانون سود:</span>
                  <span>{selectedProduct.profit_rule_label ?? "محرمانه"}</span>
                </div>
                <div className="flex justify-between font-bold">
                  <span>قیمت پیشنهادی فروش:</span>
                  <span className="tabular-nums text-[var(--primary)]">
                    {selectedProduct.proposed_selling_price_toman !== null
                      ? formatToman(selectedProduct.proposed_selling_price_toman)
                      : "محرمانه"}
                  </span>
                </div>
              </div>

              {data?.permissions?.can_publish &&
                selectedProduct.proposed_selling_price_toman !== null && (
                  <button
                    type="button"
                    onClick={() => handlePublish(selectedProduct)}
                    className="w-full py-2.5 rounded-xl bg-[var(--primary)] text-white text-sm font-medium hover:opacity-95 transition-opacity"
                  >
                    بررسی و انتشار در فروشگاه
                  </button>
                )}
            </>
          ) : (
            <p className="text-sm text-[var(--text-secondary)]">محصولی انتخاب نشده است.</p>
          )}
        </div>
      </section>
    </AdminShell>
  );
}
