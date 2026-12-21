import hashlib, hmac, os, secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, create_engine, or_, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

ROOT = Path(__file__).resolve().parent.parent
URL = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'store.db'}")
engine = create_engine(URL, connect_args={"check_same_thread": False} if URL.startswith("sqlite") else {})
DB = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
COOKIE, DAYS, ITERATIONS = "elegance_session", 7, 310_000
SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__="users"
    id: Mapped[int]=mapped_column(primary_key=True)
    full_name: Mapped[str]=mapped_column(String(120))
    email: Mapped[str]=mapped_column(String(255),unique=True,index=True)
    password_hash: Mapped[str]=mapped_column(String(255))
    is_admin: Mapped[bool]=mapped_column(Boolean,default=False)
    wishlist: Mapped[list["Wishlist"]]=relationship(cascade="all, delete-orphan")
    orders: Mapped[list["Order"]]=relationship(back_populates="user")
class Product(Base):
    __tablename__="products"
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(180),index=True)
    price: Mapped[Decimal]=mapped_column(Numeric(10,2))
    category: Mapped[str]=mapped_column(String(60),index=True)
    stock_quantity: Mapped[int]=mapped_column(Integer,default=20)
    image: Mapped[str]=mapped_column(Text)
    description: Mapped[str]=mapped_column(String(255),default="")
    tag: Mapped[str]=mapped_column(String(40),default="")
class Wishlist(Base):
    __tablename__="wishlist_items"
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    product_id: Mapped[int]=mapped_column(ForeignKey("products.id",ondelete="CASCADE"),index=True)
class Order(Base):
    __tablename__="orders"
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
    status: Mapped[str]=mapped_column(String(30),default="pending")
    total: Mapped[Decimal]=mapped_column(Numeric(10,2))
    shipping_address: Mapped[str]=mapped_column(Text)
    order_date: Mapped[datetime]=mapped_column(DateTime,default=lambda:datetime.now(timezone.utc))
    user: Mapped[User]=relationship(back_populates="orders")
    items: Mapped[list["OrderItem"]]=relationship(cascade="all, delete-orphan")
class OrderItem(Base):
    __tablename__="order_items"
    id: Mapped[int]=mapped_column(primary_key=True)
    order_id: Mapped[int]=mapped_column(ForeignKey("orders.id",ondelete="CASCADE"),index=True)
    product_id: Mapped[int]=mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str]=mapped_column(String(180))
    unit_price: Mapped[Decimal]=mapped_column(Numeric(10,2))
    quantity: Mapped[int]=mapped_column(Integer)
class LoginSession(Base):
    __tablename__="sessions"
    id: Mapped[int]=mapped_column(primary_key=True)
    token_hash: Mapped[str]=mapped_column(String(64),unique=True,index=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    expires_at: Mapped[datetime]=mapped_column(DateTime,index=True)

class Register(BaseModel):
    full_name: str=Field(min_length=2,max_length=120)
    email: EmailStr
    password: str=Field(min_length=8,max_length=128)
class Login(BaseModel):
    email: EmailStr
    password: str
class Profile(BaseModel):
    full_name: str=Field(min_length=2,max_length=120)
class Item(BaseModel):
    product_id: int
    quantity: int=Field(ge=1,le=20)
class Checkout(BaseModel):
    items: list[Item]=Field(min_length=1,max_length=30)
    shipping_address: str=Field(min_length=8,max_length=500)
class Status(BaseModel):
    status: str

app=FastAPI(title="ÉLÉGANCE Store API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","http://127.0.0.1:8000,http://localhost:8000").split(","),allow_credentials=True,allow_methods=["*"],allow_headers=["Content-Type"])
def db_dep():
    db=DB()
    try: yield db
    finally: db.close()
def password_hash(password):
    salt=secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,ITERATIONS)
    return "pbkdf2_sha256$%s$%s$%s" % (ITERATIONS, salt.hex(), digest.hex())
def password_ok(password,encoded):
    try:
        scheme,rounds,salt,digest=encoded.split("$")
        check=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),int(rounds)).hex()
        return scheme=="pbkdf2_sha256" and hmac.compare_digest(check,digest)
    except (ValueError,TypeError): return False
def user_json(u): return {"id":u.id,"full_name":u.full_name,"email":u.email,"is_admin":u.is_admin}
def signed_in(request:Request,db:Session=Depends(db_dep)):
    raw=request.cookies.get(COOKIE)
    if not raw: raise HTTPException(401,"Please sign in.")
    key=hashlib.sha256(raw.encode()).hexdigest()
    record=db.scalar(select(LoginSession).where(LoginSession.token_hash==key))
    if not record or record.expires_at.replace(tzinfo=timezone.utc)<=datetime.now(timezone.utc): raise HTTPException(401,"Session expired.")
    user=db.get(User,record.user_id)
    if not user: raise HTTPException(401,"Account not found.")
    return user
def admin(u:User=Depends(signed_in)):
    if not u.is_admin: raise HTTPException(403,"Administrator access required.")
    return u
def new_session(response,user,db):
    token=secrets.token_urlsafe(32)
    db.add(LoginSession(token_hash=hashlib.sha256(token.encode()).hexdigest(),user_id=user.id,expires_at=datetime.now(timezone.utc)+timedelta(days=DAYS)))
    response.set_cookie(COOKIE,token,httponly=True,secure=SECURE,samesite="lax",max_age=DAYS*86400,path="/")

@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)
    with DB() as db:
        if not db.scalar(select(Product.id).limit(1)):
            rows=[
            (1,"Sculptural Ceramic Vase","Lifestyle",38,"A quiet statement piece","BESTSELLER","https://images.unsplash.com/photo-1578500494198-246f612d3b3d?auto=format&fit=crop&w=800&q=85"),
            (2,"Everyday Wireless Headphones","Technology",89,"Sound, beautifully simple","NEW","https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=800&q=85"),
            (3,"Minimal Leather Tote","Accessories",64,"Your everyday companion","CURATED","https://images.unsplash.com/photo-1590874103328-eac38a683ce7?auto=format&fit=crop&w=800&q=85"),
            (4,"Soft Knit Throw","Lifestyle",52,"Comfort for slow days","FAVORITE","https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=800&q=85"),
            (5,"Classic Wrist Watch","Accessories",115,"A detail that matters","TIMELESS","https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=800&q=85"),
            (6,"Portable Desk Speaker","Technology",72,"Bring your space to life","NEW","https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=800&q=85")]
            for i,n,c,p,d,t,img in rows: db.add(Product(id=i,name=n,category=c,price=p,description=d,tag=t,image=img,stock_quantity=20))
        email=os.getenv("ADMIN_EMAIL","").strip().lower()
        pw=os.getenv("ADMIN_PASSWORD","")
        if email and pw and not db.scalar(select(User).where(User.email==email)):
            db.add(User(full_name="Store Administrator",email=email,password_hash=password_hash(pw),is_admin=True))
        db.commit()

@app.get("/api/health")
def health(): return {"status":"ok"}
@app.post("/api/auth/register")
def register(data:Register,response:Response,db:Session=Depends(db_dep)):
    email=str(data.email).lower()
    if db.scalar(select(User).where(User.email==email)): raise HTTPException(409,"Email already registered.")
    u=User(full_name=data.full_name.strip(),email=email,password_hash=password_hash(data.password))
    db.add(u); db.flush(); new_session(response,u,db); db.commit()
    return {"user":user_json(u)}
@app.post("/api/auth/login")
def login(data:Login,response:Response,db:Session=Depends(db_dep)):
    u=db.scalar(select(User).where(User.email==str(data.email).lower()))
    if not u or not password_ok(data.password,u.password_hash): raise HTTPException(401,"Email or password is incorrect.")
    new_session(response,u,db); db.commit()
    return {"user":user_json(u)}
@app.post("/api/auth/logout")
def logout(request:Request,response:Response,db:Session=Depends(db_dep)):
    raw=request.cookies.get(COOKIE)
    if raw:
        rec=db.scalar(select(LoginSession).where(LoginSession.token_hash==hashlib.sha256(raw.encode()).hexdigest()))
        if rec: db.delete(rec); db.commit()
    response.delete_cookie(COOKIE,path="/",httponly=True,secure=SECURE,samesite="lax")
    return {"message":"Signed out."}
@app.get("/api/auth/me")
def me(u:User=Depends(signed_in)): return {"user":user_json(u)}
@app.patch("/api/profile")
def profile(data:Profile,u:User=Depends(signed_in),db:Session=Depends(db_dep)):
    u.full_name=data.full_name.strip(); db.commit()
    return {"user":user_json(u)}

@app.get("/api/products")
def products(q:str="",category:str="All",min_price:float|None=None,max_price:float|None=None,sort:str="featured",db:Session=Depends(db_dep)):
    stmt=select(Product)
    if q.strip():
        term=f"%{q.strip()}%"
        stmt=stmt.where(or_(Product.name.ilike(term),Product.description.ilike(term),Product.category.ilike(term)))
    if category!="All": stmt=stmt.where(Product.category==category)
    if min_price is not None: stmt=stmt.where(Product.price>=min_price)
    if max_price is not None: stmt=stmt.where(Product.price<=max_price)
    if sort=="price_asc": stmt=stmt.order_by(Product.price.asc())
    elif sort=="price_desc": stmt=stmt.order_by(Product.price.desc())
    elif sort=="name": stmt=stmt.order_by(Product.name.asc())
    else: stmt=stmt.order_by(Product.id.asc())
    return [{"id":p.id,"name":p.name,"category":p.category,"price":float(p.price),"description":p.description,"tag":p.tag,"image":p.image,"stock_quantity":p.stock_quantity} for p in db.scalars(stmt)]
@app.get("/api/wishlist")
def wishlist(u:User=Depends(signed_in),db:Session=Depends(db_dep)):
    rows=db.scalars(select(Product).join(Wishlist,Wishlist.product_id==Product.id).where(Wishlist.user_id==u.id))
    return [{"id":p.id,"name":p.name,"price":float(p.price),"image":p.image} for p in rows]
@app.post("/api/wishlist/{pid}")
def save_wishlist(pid:int,u:User=Depends(signed_in),db:Session=Depends(db_dep)):
    if not db.get(Product,pid): raise HTTPException(404,"Product not found.")
    if not db.scalar(select(Wishlist).where(Wishlist.user_id==u.id,Wishlist.product_id==pid)):
        db.add(Wishlist(user_id=u.id,product_id=pid)); db.commit()
    return {"saved":True}
@app.delete("/api/wishlist/{pid}")
def unsave_wishlist(pid:int,u:User=Depends(signed_in),db:Session=Depends(db_dep)):
    row=db.scalar(select(Wishlist).where(Wishlist.user_id==u.id,Wishlist.product_id==pid))
    if row: db.delete(row); db.commit()
    return {"saved":False}

@app.post("/api/orders")
def checkout(data:Checkout,u:User=Depends(signed_in),db:Session=Depends(db_dep)):
    quantities={}
    for item in data.items: quantities[item.product_id]=quantities.get(item.product_id,0)+item.quantity
    found={p.id:p for p in db.scalars(select(Product).where(Product.id.in_(quantities.keys())))}
    if len(found)!=len(quantities): raise HTTPException(404,"A product no longer exists.")
    total=Decimal("0.00")
    for pid,qty in quantities.items():
        p=found[pid]
        if p.stock_quantity<qty: raise HTTPException(409,f"Not enough stock for {p.name}.")
        total+=Decimal(p.price)*qty
    order=Order(user_id=u.id,total=total,shipping_address=data.shipping_address.strip())
    db.add(order); db.flush()
    for pid,qty in quantities.items():
        p=found[pid]; p.stock_quantity-=qty
        db.add(OrderItem(order_id=order.id,product_id=pid,product_name=p.name,unit_price=p.price,quantity=qty))
    db.commit()
    return {"order_id":order.id,"status":order.status,"total":float(total),"message":"Order saved. No payment provider is connected."}
@app.get("/api/orders")
def orders(u:User=Depends(signed_in),db:Session=Depends(db_dep)):
    rows=db.scalars(select(Order).where(Order.user_id==u.id).order_by(Order.order_date.desc())).all()
    return [{"id":o.id,"status":o.status,"total":float(o.total),"order_date":o.order_date.isoformat(),"items":[{"product_name":i.product_name,"quantity":i.quantity,"unit_price":float(i.unit_price)} for i in o.items]} for o in rows]
@app.get("/api/admin/summary")
def summary(_:User=Depends(admin),db:Session=Depends(db_dep)):
    rev=sum((Decimal(x[0]) for x in db.query(Order.total).filter(Order.status!="cancelled").all()),Decimal("0"))
    return {"users":db.query(User).count(),"products":db.query(Product).count(),"orders":db.query(Order).count(),"revenue":float(rev)}
@app.get("/api/admin/orders")
def admin_orders(_:User=Depends(admin),db:Session=Depends(db_dep)):
    rows=db.scalars(select(Order).order_by(Order.order_date.desc())).all()
    return [{"id":o.id,"customer":o.user.full_name,"email":o.user.email,"status":o.status,"total":float(o.total),"order_date":o.order_date.isoformat()} for o in rows]
@app.patch("/api/admin/orders/{oid}")
def set_status(oid:int,data:Status,_:User=Depends(admin),db:Session=Depends(db_dep)):
    if data.status not in {"pending","processing","shipped","completed","cancelled"}: raise HTTPException(400,"Invalid status.")
    o=db.get(Order,oid)
    if not o: raise HTTPException(404,"Order not found.")
    o.status=data.status; db.commit()
    return {"id":o.id,"status":o.status}
@app.post("/api/admin/products",status_code=201)
def add_product(data:dict,_:User=Depends(admin),db:Session=Depends(db_dep)):
    try:
        p=Product(name=str(data["name"])[:180],category=str(data["category"])[:60],price=Decimal(str(data["price"])),stock_quantity=max(0,int(data.get("stock_quantity",0))),description=str(data.get("description",""))[:255],image=str(data.get("image",""))[:2000],tag=str(data.get("tag",""))[:40])
    except (KeyError,ValueError): raise HTTPException(400,"Provide product name, category and valid price.")
    if p.price<0: raise HTTPException(400,"Price cannot be negative.")
    db.add(p); db.commit(); db.refresh(p)
    return {"id":p.id,"name":p.name}
@app.delete("/api/admin/products/{pid}")
def delete_product(pid:int,_:User=Depends(admin),db:Session=Depends(db_dep)):
    p=db.get(Product,pid)
    if not p: raise HTTPException(404,"Product not found.")
    db.delete(p); db.commit()
    return {"deleted":True}

app.mount("/",StaticFiles(directory=ROOT,html=True),name="store")
