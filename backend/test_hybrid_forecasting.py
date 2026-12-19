from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import text

from app import create_app, db
from app.models import Business, Product, Sale


app = create_app()


with app.app_context():

    # 1. Safety check: never insert test data into the real database
    database_name = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    if database_name != "smart_inventory_test_db":
        raise RuntimeError(
            f"Wrong database selected: {database_name}. "
            "Test data insertion cancelled."
        )

    # 2. Prevent duplicate test data
    existing_business = Business.query.filter_by(
        business_name="Forecast Test Store"
    ).first()

    if existing_business:
        raise RuntimeError(
            "Forecast Test Store already exists. "
            "Test data insertion cancelled to prevent duplicates."
        )

    try:

        # 3. Create test business
        business = Business(
            business_name="Forecast Test Store",
            business_type="Retail"
        )

        db.session.add(business)
        db.session.flush()

        # 4. Create test products
        product_details = [
            ("Shirt A", "CLOTH-A", 500),
            ("Shirt B", "CLOTH-B", 550),
            ("Shirt C", "CLOTH-C", 480),
            ("Shirt D", "CLOTH-D", 520),
            ("Shirt E", "CLOTH-E", 510)
        ]

        products = {}

        for name, sku, price in product_details:

            product = Product(
                business_id=business.business_id,
                product_name=name,
                category="Clothing",
                sku=sku,
                unit_price=Decimal(str(price)),
                supplier_name="Test Supplier",
                supplier_lead_time=3
            )

            db.session.add(product)
            db.session.flush()

            products[name] = product

        # 5. Generate 30 days of sales for Shirts A, B and C
        today = date.today()

        for day in range(30):

            sale_date = today - timedelta(days=29 - day)

            quantities = {
                "Shirt A": 5 + (day % 3),
                "Shirt B": 3 + (day % 2),
                "Shirt C": 4 + (day % 4)
            }

            for product_name, quantity in quantities.items():

                product = products[product_name]

                sale = Sale(
                    product_id=product.product_id,
                    quantity_sold=quantity,
                    unit_price=product.unit_price,
                    sale_date=sale_date
                )

                db.session.add(sale)

        # 6. Generate only 7 days of sales for Shirt E
        for day in range(7):

            sale_date = today - timedelta(days=6 - day)

            product = products["Shirt E"]

            sale = Sale(
                product_id=product.product_id,
                quantity_sold=2 + (day % 2),
                unit_price=product.unit_price,
                sale_date=sale_date
            )

            db.session.add(sale)

        # 7. Commit all test records
        db.session.commit()

        print("\nTEST DATA CREATED SUCCESSFULLY")
        print("================================")

        print("Business ID:", business.business_id)

        for name, product in products.items():
            print(
                f"{name}: Product ID = {product.product_id}"
            )

        print("\nSales records:", Sale.query.join(Product).filter(
            Product.business_id == business.business_id
        ).count())

        print("================================")

    except Exception:
        db.session.rollback()
        raise