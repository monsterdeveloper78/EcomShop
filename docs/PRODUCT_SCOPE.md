# Product Scope — نوبازار (EcomShop)

## Vision
A Persian-first, RTL e-commerce platform for the Iranian market supporting two supply modes:
1. **Owned Warehouse Stock** — products stocked in our own warehouses.
2. **External Supplier Fulfillment** — products procured from external suppliers after customer order or fulfilled directly by authorized suppliers.

A single canonical product may have both owned inventory and multiple external supplier offers.

## Core Capabilities
- Public Storefront (Storefront Home, Product Detail, Cart, Checkout, Customer Account)
- Central Product Repository & Product Hub (canonical products, variants, matching, publication)
- Dynamic Pricing Engine (Toman integer/decimal arithmetic, markup/margin rules, cost floors, audit trail)
- Inventory & Procurement (owned stock reservations, supplier stock estimates, POs)
- Double-Entry Accounting (chart of accounts, balanced journal entries, order profitability)
- Unified Persian Administration Console (allowlisted domain-service-backed CRUD, roles, reports, automation)
- External Source & Integration Hub (authorized APIs, CSV/Excel/JSON imports, freshness tracking)
- Security, Audit Trails, and Observability

## Initial Market & Currency
- Market: Iran
- Primary Language: Persian (`fa`), RTL
- Customer-facing Currency: Iranian Toman (stored as exact integer Toman; 1 Toman = 10 Rial, conversions performed server-side only)
- Note: Brand name «نوبازار», sample products, prices, and metrics in development are labeled sample data.
