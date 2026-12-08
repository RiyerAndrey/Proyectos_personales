"""Insert fictitious sample data for a local demonstration.

Run from the CierreClaro directory with: python -m app.seed_demo
"""
from app.db import SessionLocal, create_schema, colombia_now
from app.models import Expense, Payment, Product, Sale, SaleItem


def main() -> None:
    create_schema()
    with SessionLocal() as db:
        if db.query(Product).count() > 0:
            print("La base de datos ya tiene productos; no se agregaron datos de demostración.")
            return

        products = [
            Product(name="Arroz 1 kg", category="Abarrotes", cost_cop=2800, price_cop=3500, stock=24, min_stock=5),
            Product(name="Aceite 900 ml", category="Abarrotes", cost_cop=6500, price_cop=7900, stock=3, min_stock=4),
            Product(name="Leche 1 L", category="Lácteos", cost_cop=3100, price_cop=3900, stock=12, min_stock=4),
            Product(name="Pan tajado", category="Panadería", cost_cop=4200, price_cop=5200, stock=8, min_stock=3),
        ]
        db.add_all(products)
        db.flush()
        sale = Sale(payment_method="cash", total_cop=7000, cost_cop=5600, created_at=colombia_now())
        db.add(sale)
        db.flush()
        db.add(SaleItem(
            sale_id=sale.id, product_id=products[0].id, product_name=products[0].name,
            quantity=2, unit_price_cop=3500, unit_cost_cop=2800, subtotal_cop=7000,
        ))
        products[0].stock -= 2
        db.add(Payment(sale_id=sale.id, amount_cop=7000, method="cash"))
        db.add(Expense(description="Compra de bolsas", category="Empaques", amount_cop=8000))
        db.commit()
        print("Datos ficticios agregados. Abre la aplicación para explorar el panel.")


if __name__ == "__main__":
    main()
