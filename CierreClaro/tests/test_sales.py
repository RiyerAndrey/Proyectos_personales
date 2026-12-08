from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)


def override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
client = TestClient(app)


def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def add_product(stock=5):
    response = client.post("/api/products", json={
        "name": "Arroz de prueba", "category": "Abarrotes",
        "cost_cop": 2500, "price_cop": 3200, "stock": stock, "min_stock": 2,
    })
    assert response.status_code == 201
    return response.json()


def test_sale_reduces_stock_and_records_payment():
    reset_db()
    product = add_product()
    response = client.post("/api/sales", json={
        "payment_method": "cash",
        "items": [{"product_id": product["id"], "quantity": 2}],
    })
    assert response.status_code == 201
    assert response.json()["total_cop"] == 6400
    assert response.json()["balance_cop"] == 0
    assert client.get("/api/products").json()[0]["stock"] == 3


def test_sale_rejects_quantity_above_stock():
    reset_db()
    product = add_product(stock=1)
    response = client.post("/api/sales", json={
        "payment_method": "cash",
        "items": [{"product_id": product["id"], "quantity": 2}],
    })
    assert response.status_code == 400
    assert client.get("/api/products").json()[0]["stock"] == 1


def test_credit_sale_accepts_partial_payment():
    reset_db()
    product = add_product()
    sale = client.post("/api/sales", json={
        "payment_method": "credit",
        "items": [{"product_id": product["id"], "quantity": 2}],
    }).json()
    payment = client.post(f"/api/sales/{sale['id']}/payments", json={
        "amount_cop": 2400, "method": "digital",
    })
    assert payment.status_code == 201
    assert payment.json()["balance_cop"] == 4000
