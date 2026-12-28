# Architecture — Modular Monolith

## Stack
- **Frontend**: Next.js (App Router), React, TypeScript, Tailwind CSS
- **Backend**: Python 3.11+, Django, Django REST Framework
- **Database**: PostgreSQL (production/Docker), SQLite (local sandbox fallback when PostgreSQL is unavailable)
- **Async / Cache**: Redis + Celery (configured for Docker/production)

## Domain Boundaries (`backend/apps/`)
- `core`: Health checks, shared money/Toman utilities, base models, audit primitives.
- `catalog`: Canonical products, categories, brands, variants, suppliers, supplier offers, storefront listings.
- `inventory`: Warehouses, owned stock, reservations, inventory movements (Phase 3+).
- `pricing`: Pricing rules, cost floors, price previews, price history (Phase 3+).
- `orders`: Cart, checkout, price snapshots, order state machine (Phase 4+).
- `accounting`: Chart of accounts, general ledger, balanced journal entries (Phase 5+).
- `accounts`: Phone-first authentication, OTP provider adapter, roles & permissions (Phase 2+).
- `integrations`: External source adapters, import jobs, freshness tracking (Phase 3+).

## Preview & Proxy Architecture
- Next.js runs on `0.0.0.0:3000` and proxies `/api/*` to Django (`http://127.0.0.1:8000/api/*`) via `next.config.ts` rewrites.
- Browser-facing code never calls `localhost` or `127.0.0.1` directly; it uses relative `/api/...` paths.
