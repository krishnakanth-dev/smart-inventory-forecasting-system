from datetime import date

from sqlalchemy import text

from app import create_app, db
from app.models import SalesDataCompleteness
from app.routes.sales import mark_sales_dates_incomplete


app = create_app()

with app.app_context():

    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    print("Connected database:", database)

    if database != "smart_inventory_test_db":
        raise RuntimeError("STOP: Test database is not active!")

    business_id = 5

    # Temporary test dates. These changes will be rolled back.
    sale_date = date(2026, 12, 13)
    import_date = date(2026, 12, 14)

    try:
        # Create temporary verified records.
        for test_date in [sale_date, import_date]:
            record = SalesDataCompleteness(
                business_id=business_id,
                sales_date=test_date,
                is_complete=True
            )
            db.session.add(record)

        db.session.flush()

        # Test 1: New sale invalidation.
        mark_sales_dates_incomplete(
            business_id,
            {sale_date}
        )

        sale_record = SalesDataCompleteness.query.filter_by(
            business_id=business_id,
            sales_date=sale_date
        ).first()

        assert sale_record.is_complete is False

        print("PASS: New sale invalidates verified date.")

        # Test 2: Historical import invalidation.
        imported_dates = {import_date}

        mark_sales_dates_incomplete(
            business_id,
            imported_dates
        )

        import_record = SalesDataCompleteness.query.filter_by(
            business_id=business_id,
            sales_date=import_date
        ).first()

        assert import_record.is_complete is False

        print("PASS: Historical import invalidates verified date.")

    finally:
        db.session.rollback()

    print("PASS: All test changes rolled back.")
    print("SUCCESS: Original database state preserved.")