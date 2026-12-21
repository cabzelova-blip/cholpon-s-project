from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Generator

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from pwdlib import PasswordHash
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, create_engine, or_, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker
from starlette.middleware.sessions import SessionMiddleware

load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    # Local development only. Production must provide a stable secret via environment.
    if os.getenv("ENVIRONMENT") == "production":
        raise RuntimeError("SECRET_KEY must be set to a random value of at least 32 characters")
    SECRET_KEY = "local-development-only-change-this-secret-key"

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./elegance.db")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
SESSION_MAX_AGE = int(os.getenv("SESSION_MAX_AGE_SECONDS", "604800"))
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "").strip().lower()
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
password_hasher = PasswordHash.recommended()

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="customer")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class LoginSession(Base):
    __tablename__ = "login_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text, default="")
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    category: Mapped[str] = mapped_column(String(60), index=True)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0)
    image_url: Mapped[str] = mapped_column(Text, default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class WishlistItem(Base):
    __tablename__ = "wishlist_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    items: Mapped[list["OrderItem"]] = relationship(cascade="all, delete-orphan")

class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str] = mapped_column(String(180))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    quantity: Mapped[int] = mapped_column(Integer)

class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class ProfileIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)

class CheckoutLine(BaseModel):
    product_id: int
    quantity: int = Field(ge=1, le=20)

class CheckoutIn(BaseModel):
    items: list[CheckoutLine] = Field(min_length=1, max_length=30)

class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str = ""
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    category: str = Field(min_length=2, max_length=60)
    stock_quantity: int = Field(ge=0)
    image_url: str = ""

class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    price: Decimal
    category: str
    stock_quantity: int
    image_url: str

app = FastAPI(title="ÉLÉGANCE Store API", version="1.0.0", description="Store accounts, catalog, wishlist and order API.")
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY, session_cookie="elegance_session", max_age=SESSION_MAX_AGE, same_site="lax", https_only=COOKIE_SECURE, path="/")
app.add_middleware(CORSMiddleware, allow_origins=[], allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Content-Type", "X-CSRF-Token"])

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    sid = request.session.get("sid")
    if not isinstance(sid, str):
        raise HTTPException(status_code=401, detail="Please log in.")
    login_session = db.scalar(select(LoginSession).where(LoginSession.token_hash == token_digest(sid)))
    if not login_session or login_session.expires_at < datetime.now(timezone.utc):
        request.session.clear()
        raise HTTPException(status_code=401, detail="Session expired. Please log in again.")
    user = db.get(User, login_session.user_id)
    if not user:
        request.session.clear()
        raise HTTPException(status_code=401, detail="Account not found.")
    return user

def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    return user

def public_user(user: User) -> dict:
    return {"id": user.id, "full_name": user.full_name, "email": user.email, "role": user.role}

def public_product(p: Product) -> dict:
    return {"id": p.id, "name": p.name, "description": p.description, "price": str(p.price), "category": p.category, "stock_quantity": p.stock_quantity, "image_url": p.image_url}

@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(Product.id).limit(1)) is None:
            samples = [
                ("Sculptural Ceramic Vase", "A quiet statement piece", "38.00", "Lifestyle", 12, "https://images.unsplash.com/photo-1578500494198-246f612d3b3d?auto=format&fit=crop&w=800&q=85"),
                ("Everyday Wireless Headphones", "Sound, beautifully simple", "89.00", "Technology", 8, "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=800&q=85"),
                ("Minimal Leather Tote", "Your everyday companion", "64.00", "Accessories", 10, "https://images.unsplash.com/photo-1590874103328-eac38a683ce7?auto=format&fit=crop&w=800&q=85"),
                ("Soft Knit Throw", "Comfort for slow days", "52.00", "Lifestyle", 9, "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=800&q=85"),
                ("Classic Wrist Watch", "A detail that matters", "115.00", "Accessories", 5, "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=800&q=85"),
                ("Portable Desk Speaker", "Bring your space to life", "72.00", "Technology", 7, "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=800&q=85"),
            ]
            db.add_all([Product(name=n, description=d, price=Decimal(price), category=c, stock_quantity=q, image_url=image) for n,d,price,c,q,image in samples])
            db.commit()

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "ÉLÉGANCE Store API"}

@app.post("/api/auth/register", status_code=201)
def register(data: RegisterIn, request: Request, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    role = "admin" if ADMIN_EMAIL and email == ADMIN_EMAIL else "customer"
    user = User(full_name=data.full_name.strip(), email=email, password_hash=password_hasher.hash(data.password), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    sid = secrets.token_urlsafe(32)
    db.add(LoginSession(token_hash=token_digest(sid), user_id=user.id, expires_at=datetime.now(timezone.utc) + timedelta(seconds=SESSION_MAX_AGE)))
    db.commit()
    request.session.clear()
    request.session["sid"] = sid
    return {"user": public_user(user)}

@app.post("/api/auth/login")
def login(data: LoginIn, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if not user or not password_hasher.verify(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    sid = secrets.token_urlsafe(32)
    db.add(LoginSession(token_hash=token_digest(sid), user_id=user.id, expires_at=datetime.now(timezone.utc) + timedelta(seconds=SESSION_MAX_AGE)))
    db.commit()
    request.session.clear()
    request.session["sid"] = sid
    return {"user": public_user(user)}

@app.post("/api/auth/logout")
def logout(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sid = request.session.get("sid")
    if sid:
        row = db.scalar(select(LoginSession).where(LoginSession.token_hash == token_digest(sid)))
        if row:
            db.delete(row)
            db.commit()
    request.session.clear()
    return {"message": "Logged out."}

@app.get("/api/auth/me")
def me(user: User = Depends(get_current_user)):
    return {"user": public_user(user)}

@app.get("/api/profile")
def get_profile(user: User = Depends(get_current_user)):
    return {"user": public_user(user)}

@app.patch("/api/profile")
def update_profile(data: ProfileIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.full_name = data.full_name.strip()
    db.commit()
    return {"user": public_user(user)}

@app.get("/api/products")
def list_products(q: str | None = None, category: str | None = None, min_price: Decimal | None = Query(default=None, ge=0), max_price: Decimal | None = Query(default=None, ge=0), sort: str = "featured", db: Session = Depends(get_db)):
    stmt = select(Product).where(Product.active.is_(True))
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(term), Product.description.ilike(term), Product.category.ilike(term)))
    if category and category.lower() != "all":
        stmt = stmt.where(Product.category.ilike(category))
    if min_price is not None:
        stmt = stmt.where(Product.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=422, detail="min_price cannot exceed max_price.")
    if sort == "price_asc": stmt = stmt.order_by(Product.price.asc())
    elif sort == "price_desc": stmt = stmt.order_by(Product.price.desc())
    elif sort == "name": stmt = stmt.order_by(Product.name.asc())
    else: stmt = stmt.order_by(Product.id.asc())
    return {"items": [public_product(p) for p in db.scalars(stmt).all()]}

@app.get("/api/wishlist")
def get_wishlist(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(WishlistItem).where(WishlistItem.user_id == user.id)).all()
    products = [db.get(Product, row.product_id) for row in rows]
    return {"items": [public_product(p) for p in products if p and p.active]}

@app.post("/api/wishlist/{product_id}", status_code=201)
def add_wishlist(product_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product or not product.active:
        raise HTTPException(status_code=404, detail="Product not found.")
    exists = db.scalar(select(WishlistItem).where(WishlistItem.user_id == user.id, WishlistItem.product_id == product_id))
    if not exists:
        db.add(WishlistItem(user_id=user.id, product_id=product_id))
        db.commit()
    return {"message": "Saved to wishlist."}

@app.delete("/api/wishlist/{product_id}")
def remove_wishlist(product_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(WishlistItem).where(WishlistItem.user_id == user.id, WishlistItem.product_id == product_id))
    if row:
        db.delete(row)
        db.commit()
    return {"message": "Removed from wishlist."}

@app.post("/api/checkout", status_code=201)
def checkout(data: CheckoutIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Prices and stock are always read from the database; never trust browser totals.
    quantities: dict[int, int] = {}
    for line in data.items:
        quantities[line.product_id] = quantities.get(line.product_id, 0) + line.quantity
    products = {pid: db.get(Product, pid) for pid in quantities}
    if any(not p or not p.active for p in products.values()):
        raise HTTPException(status_code=400, detail="One or more products are unavailable.")
    for pid, quantity in quantities.items():
        if products[pid].stock_quantity < quantity:
            raise HTTPException(status_code=409, detail=f"Not enough stock for {products[pid].name}.")
    total = sum((products[pid].price * quantity for pid, quantity in quantities.items()), Decimal("0.00"))
    order = Order(user_id=user.id, total=total, status="pending")
    db.add(order)
    db.flush()
    for pid, quantity in quantities.items():
        product = products[pid]
        product.stock_quantity -= quantity
        order.items.append(OrderItem(product_id=pid, product_name=product.name, unit_price=product.price, quantity=quantity))
    db.commit()
    db.refresh(order)
    return {"order_id": order.id, "status": order.status, "total": str(order.total), "message": "Order created. No payment has been collected."}

def serialize_order(order: Order) -> dict:
    return {"id": order.id, "status": order.status, "total": str(order.total), "created_at": order.created_at.isoformat(), "items": [{"product_id": i.product_id, "name": i.product_name, "unit_price": str(i.unit_price), "quantity": i.quantity} for i in order.items]}

@app.get("/api/orders")
def my_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc())).all()
    return {"items": [serialize_order(o) for o in orders]}

@app.get("/api/orders/{order_id}")
def order_detail(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.get(Order, order_id)
    if not order or order.user_id != user.id:
        raise HTTPException(status_code=404, detail="Order not found.")
    return serialize_order(order)

@app.get("/api/admin/summary")
def admin_summary(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return {"customers": db.scalar(select(User.id).where(User.role == "customer").count()) if False else len(db.scalars(select(User.id).where(User.role == "customer")).all()), "products": len(db.scalars(select(Product.id)).all()), "orders": len(db.scalars(select(Order.id)).all())}

@app.get("/api/admin/orders")
def admin_orders(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    orders = db.scalars(select(Order).order_by(Order.created_at.desc())).all()
    return {"items": [{"id": o.id, "customer_id": o.user_id, **serialize_order(o)} for o in orders]}

@app.patch("/api/admin/orders/{order_id}")
def admin_update_order(order_id: int, new_status: str = Query(pattern="^(pending|processing|shipped|completed|cancelled)$"), _: User = Depends(require_admin), db: Session = Depends(get_db)):
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    order.status = new_status
    db.commit()
    return serialize_order(order)

@app.post("/api/admin/products", status_code=201)
def admin_create_product(data: ProductIn, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    product = Product(**data.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return public_product(product)

@app.patch("/api/admin/products/{product_id}")
def admin_update_product(product_id: int, data: ProductIn, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    for key, value in data.model_dump().items():
        setattr(product, key, value)
    db.commit()
    return public_product(product)

@app.delete("/api/admin/products/{product_id}")
def admin_archive_product(product_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    product.active = False
    db.commit()
    return {"message": "Product archived."}
