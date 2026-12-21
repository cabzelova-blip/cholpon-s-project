# ÉLÉGANCE — Store project

FastAPI backend for the existing storefront.

## Run locally
1. Use Python 3.11+ and create a virtual environment.
2. Install: `pip install -r requirements.txt`.
3. Optionally set `ADMIN_EMAIL` and `ADMIN_PASSWORD` before first startup. Never commit real credentials.
4. Run from the repository root: `uvicorn backend.app:app --reload`.
5. Open http://127.0.0.1:8000. API documentation: http://127.0.0.1:8000/docs.

SQLite `store.db` is created automatically and six demo products are seeded on first startup.

## Included features
- Registration, login, logout and profile editing.
- Salted PBKDF2-HMAC-SHA256 password hashes.
- Random server-side sessions; browser cookie is HttpOnly and SameSite=Lax; only a SHA-256 token hash is stored.
- Product search, category, price-range and sorting filters.
- Customer wishlist and order history.
- Checkout recalculates totals and checks inventory on the server. No payment provider is connected.
- Admin summary, product create/delete and order status management.

## Main API routes
| Method | Route | Access |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login` | Public |
| POST | `/api/auth/logout` | Public |
| GET | `/api/auth/me` | Customer |
| PATCH | `/api/profile` | Customer |
| GET | `/api/products?q=&category=&min_price=&max_price=&sort=` | Public |
| GET/POST/DELETE | `/api/wishlist`, `/api/wishlist/{product_id}` | Customer |
| POST/GET | `/api/orders` | Customer |
| GET | `/api/admin/summary`, `/api/admin/orders` | Admin |
| PATCH | `/api/admin/orders/{order_id}` | Admin |
| POST/DELETE | `/api/admin/products`, `/api/admin/products/{product_id}` | Admin |

## Deployment
Use HTTPS and set `COOKIE_SECURE=true`. Keep admin credentials in environment variables, restrict CORS to the exact frontend origin, and use PostgreSQL with backups for multi-user hosting. Add CSRF protection before cross-site cookie requests. This is an educational starter, not a payment-ready store; integrate a payment provider and verify its webhooks before marking orders paid.
