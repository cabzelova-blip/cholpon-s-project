# ÉLÉGANCE backend features

The FastAPI service in `backend/app/main.py` adds the server-side foundation for the five planned store features. The existing static storefront is preserved; its browser UI still needs to be connected to these endpoints.

## Run locally

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
# Replace SECRET_KEY with a long random value before exposing the service.
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for interactive API documentation. SQLite is used locally and the `DATABASE_URL` setting can point to PostgreSQL.

## Implemented API

### 1. User authentication
- `POST /api/auth/register` — creates an account and signs it in.
- `POST /api/auth/login` — verifies the password and starts a session.
- `POST /api/auth/logout` — revokes the server-side session.
- `GET /api/auth/me` — returns the current account.
- Passwords are hashed with Argon2id via pwdlib; plaintext passwords are never stored.
- The browser receives a signed, HttpOnly, SameSite=Lax session cookie. The cookie contains an opaque random session ID; only its SHA-256 digest is stored in the database. Sessions expire and can be revoked.

### 2. Customer profiles and wishlist
- `GET /api/profile`, `PATCH /api/profile`
- `GET /api/wishlist`, `POST /api/wishlist/{product_id}`, `DELETE /api/wishlist/{product_id}`
- Wishlist rows are scoped to the authenticated user.

### 3. Product search and filters
- `GET /api/products?q=...&category=...&min_price=...&max_price=...&sort=price_asc`
- Search covers product name, description and category. Sorting supports `featured`, `price_asc`, `price_desc`, and `name`.

### 4. Checkout and order management
- `POST /api/checkout` creates a pending order for the signed-in customer.
- The server recalculates totals from database prices and checks stock; it does not trust client-submitted prices.
- `GET /api/orders` and `GET /api/orders/{id}` expose only the current customer's orders.
- This is a demo order flow: no card data is collected and no payment provider is connected.

### 5. Admin dashboard API
- `GET /api/admin/summary`, `GET /api/admin/orders`
- `PATCH /api/admin/orders/{id}?new_status=processing`
- `POST /api/admin/products`, `PATCH /api/admin/products/{id}`, `DELETE /api/admin/products/{id}` (archives a product).
- Admin routes require the database role `admin`. Set `ADMIN_EMAIL` in the environment before registering the intended administrator account. Do not expose an admin-role field in public registration.

## Data and security notes

- Set `SECRET_KEY` to a unique random secret and `COOKIE_SECURE=true` behind HTTPS in production.
- Keep `.env` out of Git; never commit passwords, session secrets or API keys.
- Use HTTPS in deployment. Configure an explicit CORS allow-list if the frontend is hosted on a different origin.
- Before production, add CSRF protection for cookie-authenticated state-changing requests, rate limiting for login/registration, email verification, password reset, database migrations, audit logs, and a real payment provider with verified webhooks.
- The API currently supports demo checkout only. A pending order is not proof of payment.
