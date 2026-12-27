# Decisions & Assumptions

1. **Repository State**: Started from an empty repository (`README.md` only). Chose the preferred stack: Next.js + TypeScript + Tailwind CSS + Django + DRF.
2. **Database in Sandbox**: PostgreSQL and Redis are not installed in the sandbox environment. Django defaults to SQLite when `DATABASE_URL` is not set to Postgres, while `docker-compose.yml` provides PostgreSQL + Redis for containerized environments.
3. **Money Representation**: All customer-facing prices and internal Toman amounts are stored as integer Toman (`BigIntegerField`) to avoid binary floating-point errors. Rial conversions (×10) are performed server-side only when interfacing with Rial-based gateways.
4. **Visual Design**: Implemented using the explicit Warm Modern tokens and screen specifications. Figma was not accessed directly.
5. **Sample Data**: All products, suppliers, prices, and metrics in `seed_demo_data` are clearly labeled sample data for development.
