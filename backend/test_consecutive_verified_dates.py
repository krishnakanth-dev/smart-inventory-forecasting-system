from datetime import date

from app import create_app, db
from sqlalchemy import text

from app.models import SalesDataCompleteness
from app.ml.data_loader import load_sales_data
from app.ml.verified_data import prepare_verified_daily_demand


app = create_app()

with app.app_context():

    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    print("Connected database:", database)

    assert database == "smart_inventory_test_db", (
        "STOP: Not connected to test database!"
    )

    try:
        # Confirm December 14 does not already have a record.
        existing = SalesDataCompleteness.query.filter_by(
            business_id=5,
            sales_date=date(2026, 12, 14)
        ).first()

        assert existing is None, (
            "December 14 already has a record. Test stopped safely."
        )

        # Temporarily add December 14 inside the current transaction.
        test_record = SalesDataCompleteness(
            business_id=5,
            sales_date=date(2026, 12, 14),
            is_complete=True
        )

        db.session.add(test_record)
        db.session.flush()

        sales = load_sales_data(5)

        result = prepare_verified_daily_demand(5, sales)

        verified_dates = result["date"].nunique()
        products = result["product_id"].nunique()

        print("\nVerified data:")
        print(result.to_string(index=False))

        print("\nVerified dates:", verified_dates)
        print("Products:", products)
        print("Total rows:", len(result))

        assert verified_dates == 2
        assert products == 5
        assert len(result) == 10

        print("\nSUCCESS: Consecutive verified dates work correctly.")

    finally:
        # Remove the temporary record and undo all test changes.
        db.session.rollback()

        print("Test transaction rolled back.")

        restored = SalesDataCompleteness.query.filter_by(
            business_id=5,
            sales_date=date(2026, 12, 14)
        ).first()

        assert restored is None

        print("SUCCESS: Original database state preserved.")