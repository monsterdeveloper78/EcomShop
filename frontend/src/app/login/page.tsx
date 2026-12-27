"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"otp" | "password">("otp");
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleRequestOtp(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    const res = await fetch("/api/auth/otp/request/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone_number: phone }),
    });
    const data = await res.json();
    if (!res.ok) {
      setError(data.detail || "خطا در درخواست کد تأیید");
      return;
    }
    setOtpSent(true);
    setMessage("درخواست کد ثبت شد (آداپتور توسعه: پیامک واقعی ارسال نمی‌شود).");
  }

  async function handleVerifyOtp(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const res = await fetch("/api/auth/otp/verify/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone_number: phone, code }),
    });
    const data = await res.json();
    if (!res.ok) {
      setError(data.detail || "کد تأیید نامعتبر است");
      return;
    }
    router.push("/account");
  }

  async function handlePasswordLogin(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const res = await fetch("/api/auth/login/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone_number: phone, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      setError(data.detail || "ورود ناموفق بود");
      return;
    }
    router.push("/account");
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 bg-[var(--background)]">
      <div className="w-full max-w-md rounded-3xl border border-[var(--border)] bg-[var(--surface)] p-6 sm:p-8 space-y-6">
        <div className="flex items-center justify-between">
          <Link href="/" className="text-xl font-bold text-[var(--primary)]">
            نوبازار
          </Link>
          <span className="text-xs text-[var(--text-secondary)]">ورود / ثبت‌نام</span>
        </div>

        <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-[var(--background)] border border-[var(--border)] text-sm">
          <button
            type="button"
            onClick={() => setMode("otp")}
            className={`py-2 rounded-lg font-medium ${
              mode === "otp" ? "bg-[var(--primary)] text-white" : "text-[var(--text-secondary)]"
            }`}
          >
            کد یک‌بارمصرف
          </button>
          <button
            type="button"
            onClick={() => setMode("password")}
            className={`py-2 rounded-lg font-medium ${
              mode === "password" ? "bg-[var(--primary)] text-white" : "text-[var(--text-secondary)]"
            }`}
          >
            رمز عبور
          </button>
        </div>

        {error && (
          <div className="rounded-xl border border-red-300 bg-red-50 p-3 text-xs text-red-800">
            {error}
          </div>
        )}
        {message && (
          <div className="rounded-xl border border-[var(--border)] bg-[var(--accent-soft)] p-3 text-xs text-[var(--text-primary)]">
            {message}
          </div>
        )}

        {mode === "otp" ? (
          <form onSubmit={otpSent ? handleVerifyOtp : handleRequestOtp} className="space-y-4">
            <div>
              <label className="block text-xs text-[var(--text-secondary)] mb-1">شماره موبایل</label>
              <input
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="09123456789"
                required
                className="w-full rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 py-2.5 text-sm"
              />
            </div>
            {otpSent && (
              <div>
                <label className="block text-xs text-[var(--text-secondary)] mb-1">کد تأیید ۶ رقمی</label>
                <input
                  type="text"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="123456"
                  required
                  className="w-full rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 py-2.5 text-sm"
                />
              </div>
            )}
            <button
              type="submit"
              className="w-full py-3 rounded-xl bg-[var(--primary)] text-white text-sm font-medium hover:opacity-95"
            >
              {otpSent ? "تأیید و ورود" : "دریافت کد تأیید"}
            </button>
          </form>
        ) : (
          <form onSubmit={handlePasswordLogin} className="space-y-4">
            <div>
              <label className="block text-xs text-[var(--text-secondary)] mb-1">شماره موبایل</label>
              <input
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="09123456789"
                required
                className="w-full rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-[var(--text-secondary)] mb-1">رمز عبور</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 py-2.5 text-sm"
              />
            </div>
            <button
              type="submit"
              className="w-full py-3 rounded-xl bg-[var(--primary)] text-white text-sm font-medium hover:opacity-95"
            >
              ورود با رمز عبور
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
