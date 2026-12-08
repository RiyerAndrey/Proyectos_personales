from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db import colombia_now, create_schema, get_db
from app.models import Expense, Payment, Product, Sale, SaleItem

BASE_DIR = Path(__file__).resolve().parent


class ProductInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(default="General", max_length=80)
    cost_cop: int = Field(ge=0)
    price_cop: int = Field(gt=0)
    stock: int = Field(ge=0)
    min_stock: int = Field(default=3, ge=0)


class SaleLineInput(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=10000)


class SaleInput(BaseModel):
    payment_method: str = Field(pattern="^(cash|digital|credit)$")
    items: list[SaleLineInput] = Field(min_length=1, max_length=30)


class ExpenseInput(BaseModel):
    description: str = Field(min_length=2, max_length=160)
    category: str = Field(default="General", max_length=80)
    amount_cop: int = Field(gt=0)


class PaymentInput(BaseModel):
    amount_cop: int = Field(gt=0)
    method: str = Field(pattern="^(cash|digital)$")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_schema()
    yield


app = FastAPI(
    title="CierreClaro API",
    version="0.1.0",
    description="Control simple de ventas, gastos e inventario para pequeños negocios.",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "app": "CierreClaro", "version": app.version}


def product_out(p: Product) -> dict:
    return {
        "id": p.id, "name": p.name, "category": p.category,
        "cost_cop": p.cost_cop, "price_cop": p.price_cop,
        "stock": p.stock, "min_stock": p.min_stock,
        "low_stock": p.stock <= p.min_stock,
    }


def sale_out(db: Session, sale_id: int) -> dict:
    sale = db.scalar(
        select(Sale)
        .options(selectinload(Sale.items), selectinload(Sale.payments))
        .where(Sale.id == sale_id)
    )
    paid = sum(payment.amount_cop for payment in sale.payments)
    return {
        "id": sale.id,
        "created_at": sale.created_at.isoformat(),
        "payment_method": sale.payment_method,
        "total_cop": sale.total_cop,
        "cost_cop": sale.cost_cop,
        "paid_cop": paid,
        "balance_cop": max(sale.total_cop - paid, 0),
        "items": [
            {"product_name": item.product_name, "quantity": item.quantity,
             "unit_price_cop": item.unit_price_cop, "subtotal_cop": item.subtotal_cop}
            for item in sale.items
        ],
    }


@app.get("/api/products")
def list_products(db: Session = Depends(get_db)):
    return [product_out(p) for p in db.scalars(select(Product).order_by(Product.name)).all()]


@app.post("/api/products", status_code=201)
def add_product(payload: ProductInput, db: Session = Depends(get_db)):
    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product_out(product)


@app.post("/api/sales", status_code=201)
def add_sale(payload: SaleInput, db: Session = Depends(get_db)):
    quantities: dict[int, int] = {}
    for line in payload.items:
        quantities[line.product_id] = quantities.get(line.product_id, 0) + line.quantity

    products: dict[int, Product] = {}
    for product_id, quantity in quantities.items():
        product = db.get(Product, product_id)
        if not product:
            raise HTTPException(status_code=404, detail=f"No existe el producto con id {product_id}.")
        if product.stock < quantity:
            raise HTTPException(status_code=400, detail=f"Inventario insuficiente para {product.name}.")
        products[product_id] = product

    sale = Sale(payment_method=payload.payment_method, total_cop=0, cost_cop=0)
    db.add(sale)
    db.flush()
    total = cost_total = 0
    for product_id, quantity in quantities.items():
        product = products[product_id]
        subtotal = product.price_cop * quantity
        item_cost = product.cost_cop * quantity
        total += subtotal
        cost_total += item_cost
        product.stock -= quantity
        db.add(SaleItem(
            sale_id=sale.id, product_id=product.id, product_name=product.name,
            quantity=quantity, unit_price_cop=product.price_cop,
            unit_cost_cop=product.cost_cop, subtotal_cop=subtotal,
        ))
    sale.total_cop = total
    sale.cost_cop = cost_total
    if payload.payment_method in ("cash", "digital"):
        db.add(Payment(sale_id=sale.id, amount_cop=total, method=payload.payment_method))
    db.commit()
    return sale_out(db, sale.id)


@app.get("/api/sales")
def list_sales(limit: int = 20, db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Sale).order_by(Sale.created_at.desc()).limit(max(1, min(limit, 100)))
    ).all()
    return [sale_out(db, sale.id) for sale in rows]


@app.get("/api/receivables")
def receivables(db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Sale).options(selectinload(Sale.payments), selectinload(Sale.items))
        .order_by(Sale.created_at.desc())
    ).all()
    result = []
    for sale in rows:
        paid = sum(payment.amount_cop for payment in sale.payments)
        balance = sale.total_cop - paid
        if balance > 0:
            result.append({
                "sale_id": sale.id, "created_at": sale.created_at.isoformat(),
                "total_cop": sale.total_cop, "paid_cop": paid, "balance_cop": balance,
                "items": ", ".join(f"{item.quantity} × {item.product_name}" for item in sale.items),
            })
    return result


@app.post("/api/sales/{sale_id}/payments", status_code=201)
def add_payment(sale_id: int, payload: PaymentInput, db: Session = Depends(get_db)):
    sale = db.scalar(
        select(Sale).options(selectinload(Sale.payments)).where(Sale.id == sale_id)
    )
    if not sale:
        raise HTTPException(status_code=404, detail="Venta no encontrada.")
    balance = sale.total_cop - sum(payment.amount_cop for payment in sale.payments)
    if payload.amount_cop > balance:
        raise HTTPException(status_code=400, detail="El abono supera el saldo pendiente.")
    db.add(Payment(sale_id=sale.id, amount_cop=payload.amount_cop, method=payload.method))
    db.commit()
    return sale_out(db, sale_id)


@app.post("/api/expenses", status_code=201)
def add_expense(payload: ExpenseInput, db: Session = Depends(get_db)):
    expense = Expense(**payload.model_dump())
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return {
        "id": expense.id, "description": expense.description,
        "category": expense.category, "amount_cop": expense.amount_cop,
        "created_at": expense.created_at.isoformat(),
    }


@app.get("/api/expenses")
def list_expenses(limit: int = 20, db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Expense).order_by(Expense.created_at.desc()).limit(max(1, min(limit, 100)))
    ).all()
    return [
        {"id": e.id, "description": e.description, "category": e.category,
         "amount_cop": e.amount_cop, "created_at": e.created_at.isoformat()}
        for e in rows
    ]


@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    now = colombia_now()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    sales = db.scalars(
        select(Sale).options(selectinload(Sale.payments))
        .where(Sale.created_at >= start, Sale.created_at < end)
    ).all()
    expenses = db.scalars(
        select(Expense).where(Expense.created_at >= start, Expense.created_at < end)
    ).all()
    payments = db.scalars(
        select(Payment).where(Payment.created_at >= start, Payment.created_at < end)
    ).all()
    gross_sales = sum(s.total_cop for s in sales)
    cogs = sum(s.cost_cop for s in sales)
    operating_expenses = sum(e.amount_cop for e in expenses)
    cash = sum(p.amount_cop for p in payments if p.method == "cash")
    digital = sum(p.amount_cop for p in payments if p.method == "digital")
    all_sales = db.scalars(
        select(Sale).options(selectinload(Sale.payments))
    ).all()
    open_receivables = sum(
        max(s.total_cop - sum(p.amount_cop for p in s.payments), 0) for s in all_sales
    )
    low_stock = db.scalar(
        select(func.count(Product.id)).where(Product.stock <= Product.min_stock)
    ) or 0
    last_sales = db.scalars(select(Sale).order_by(Sale.created_at.desc()).limit(5)).all()
    return {
        "gross_sales_cop": gross_sales, "cash_received_cop": cash,
        "digital_received_cop": digital, "cogs_cop": cogs,
        "gross_profit_cop": gross_sales - cogs, "expenses_cop": operating_expenses,
        "estimated_result_cop": gross_sales - cogs - operating_expenses,
        "open_receivables_cop": open_receivables, "sales_count": len(sales),
        "low_stock_count": low_stock,
        "last_sales": [sale_out(db, s.id) for s in last_sales],
    }
