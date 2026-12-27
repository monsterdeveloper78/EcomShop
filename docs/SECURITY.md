# Security Architecture & Threat Model

## Threat Model & Controls (OWASP ASVS / Top 10 / API Security)
- **Authentication & OTP Abuse**: Phone-first auth (`apps.accounts`) hashes OTPs with SHA-256, enforces 3-minute expiry, single-use, 5-attempt lockout, and 5-minute request throttling. Passwords use Django PBKDF2/Argon2 hashers.
- **Authorization & IDOR/BOLA**: All user-owned resources (e.g., `CustomerAddress`) filter strictly by `request.user`. Admin endpoints enforce server-side role checks.
- **Mass Assignment & Arbitrary ORM/SQL**: Unified Admin Registry (`apps.core.admin_registry`) uses an explicit allowlist of models and writable fields; no raw SQL or arbitrary ORM queries are exposed.
- **Money & Price Tampering**: All Toman amounts use exact integer/Decimal arithmetic; cost-floor invariants are enforced server-side before publication.
- **Secrets & Logging**: `.env` is gitignored; `.env.example` contains no secrets. OTPs, passwords, and tokens are never logged.
- **MFA Readiness**: Privileged role MFA is marked as an integration boundary pending TOTP/SMS provider configuration before production.
