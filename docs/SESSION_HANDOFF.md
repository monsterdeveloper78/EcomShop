# Session Handoff — Phase 2 (Identity & Accounts)

## Current Branch
- `arena/2ffb718f-ecomshop` (branched from `main` at `bdbb7043c8906430632e3e77aec194f56151164f`)

## What Is Actually Implemented
- **Phase 1**: Documentation, Django+DRF backend, Next.js+Tailwind Warm Modern RTL frontend with 4 approved screens, live preview servers.
- **Phase 2 (`apps/accounts`)**:
  - Custom `User` model with normalized Iranian mobile `phone_number` as `USERNAME_FIELD` and 7 roles (`superuser`, `store_manager`, `finance_manager`, `warehouse_manager`, `content_manager`, `support_agent`, `customer`).
  - `OTPChallenge` with SHA-256 hashed codes, 3-minute expiry, single-use, 5-attempt limit, and 5-minute request throttling.
  - Injectable `SMSProvider` adapter (`NullDevSMSProvider` for local dev).
  - `CustomerAddress` with strict per-user isolation.
  - Endpoints: `/api/auth/otp/request/`, `/api/auth/otp/verify/`, `/api/auth/login/`, `/api/auth/logout/`, `/api/auth/me/`, `/api/auth/addresses/`.

## Tests Run & Results
- `backend/.venv/bin/pytest backend/` — **7 passed** (including OTP single-use/replay protection and cross-user address isolation).
- `npm run build` in `frontend/` — **passed**.

## How to Run Locally
1. Backend:
   ```bash
   backend/.venv/bin/python backend/manage.py migrate
   backend/.venv/bin/python backend/manage.py seed_demo_data
   backend/.venv/bin/python backend/manage.py runserver 0.0.0.0:8000
   ```
2. Frontend:
   ```bash
   cd frontend && npm run dev -- --hostname 0.0.0.0 --port 3000
   ```

## Exact Next Tasks (Phase 2)
1. Implement `apps/accounts` with phone-first authentication (OTP provider adapter + password login), roles, and permissions.
2. Expand `apps/catalog` with variants, attributes, media, and allowlisted Admin Registry foundations.
3. Add `docs/SECURITY.md` and `docs/INTEGRATIONS.md`.
