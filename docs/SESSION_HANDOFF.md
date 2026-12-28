# Session Handoff — EcomShop (نوبازار)

## Current Branch & Pull Request
- **Branch**: `arena/2ffb718f-ecomshop` (branched from `main` at `bdbb7043c8906430632e3e77aec194f56151164f`)
- **Pull Request**: `https://github.com/monsterdeveloper78/EcomShop/pull/1` (open, not merged)

## What Is Working (Implemented & Tested)
- **Backend (`backend/` — Django 5.2 + DRF)**:
  - `apps/core`: Health check (`/api/health/`), exact integer Toman/Rial & `Decimal` markup/margin math (`money.py`), allowlisted Admin Registry (`/api/admin/registry/`), `ScheduledJob` with transactional overlap lock (`acquire_lock`/`release_lock`), role-aware `/api/admin/reports/summary/` and `/api/admin/jobs/`.
  - `apps/accounts`: Phone-first `User` (`09XXXXXXXXX`), 7 roles, HMAC-SHA256 `OTPChallenge` (expiry, single-use, attempt-limit, prior-OTP invalidation, configurable throttling), cache-backed `password_login` throttling, `NullDevSMSProvider` (dev-only), and per-user isolated `CustomerAddress`.
  - `apps/catalog`: `Category`, `Brand`, `CanonicalProduct`, `Supplier`, `SupplierOffer`, `seed_demo_data`, storefront endpoints, and role-protected admin endpoints (`/api/admin/dashboard/`, `/api/admin/products/`, `/api/admin/products/<id>/publish/`) with cost masking and independent `can_publish` permission.
  - `apps/inventory`: `Warehouse`, `StockLevel`, `InventoryMovement`, `StockReservation`, and `reserve_owned_stock()` (`select_for_update()`).
  - `apps/orders`: `Cart`, `CartItem`, `Order` (with `checkout_idempotency_key`), `OrderItem`, `PaymentTransaction`, atomic `checkout_view` (rolls back all writes and preserves cart on insufficient stock; distinguishes `OWNED`/`HYBRID` warehouse stock from `SUPPLIER` fresh offers), and fail-closed `verify_payment_idempotent` (dev-only `null_dev` in `DEBUG=True`).
  - `apps/accounting`: `Account`, `JournalEntry`, `JournalLine`, idempotent `post_balanced_entry()`, and `reverse_journal_entry()`.
- **Frontend (`frontend/` — Next.js 16 + TypeScript + Tailwind CSS)**:
  - Persian-first RTL (`dir="rtl"`, `lang="fa"`) with Warm Modern tokens.
  - Routes: `/`, `/products/[slug]`, `/login`, `/checkout`, `/account`, `/admin`, `/admin/products`.

## Tests & Build Results
- `backend/.venv/bin/pytest backend/` — **18 passed, 1 skipped** (`test_concurrent_inventory_reservation_postgres` skipped on SQLite; runs on PostgreSQL 16 in `.github/workflows/ci.yml`).
- `npm run build` in `frontend/` — **passed** (9 routes).
- **GitHub Actions**: Run `52105363000` on `arena/2ffb718f-ecomshop` completed with `success`.

## Known Limitations & External Dependencies
- Real SMS provider, real payment gateway, and authorized supplier feed connectors are unconfigured (dev-only adapters only).
- `Vazirmatn` font uses system fallback (`Tahoma`) because `fonts.googleapis.com` is blocked in the sandbox; add `next/font/local` for offline/self-hosted font.
- Accounting currently posts a simplified dev sales entry on simulated payment; shipping, tax, COGS, and Iranian tax compliance require accountant review before production.

## Priority Next Steps for Codex
1. Add `next/font/local` for `Vazirmatn`.
2. Build admin UIs for Pricing Rules, Accounting Ledger, and Notification Center.
3. Wire real SMS, Payment Gateway, and authorized Supplier adapters when credentials are provided.
