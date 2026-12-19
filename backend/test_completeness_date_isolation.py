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

    affected_date = date(2026, 12, 14)
    unaffected_date = date(2026, 12, 15)

    try:
        # Reuse December 14 if it already exists.
        record_one = SalesDataCompleteness.query.filter_by(
            business_id=business_id,
            sales_date=affected_date
        ).first()

        if record_one is None:
            record_one = SalesDataCompleteness(
                business_id=business_id,
                sales_date=affected_date,
                is_complete=True
            )
            db.session.add(record_one)
        else:
            record_one.is_complete = True

        # Reuse the existing December 15 record.
        record_two = SalesDataCompleteness.query.filter_by(
            business_id=business_id,
            sales_date=unaffected_date
        ).first()

        if record_two is None:
            raise RuntimeError(
                "December 15 verification record does not exist."
            )

        if not record_two.is_complete:
            raise RuntimeError(
                "December 15 is not currently verified."
            )

        db.session.flush()

        # Invalidate only December 14.
        mark_sales_dates_incomplete(
            business_id,
            {affected_date}
        )

        db.session.flush()

        assert record_one.is_complete is False
        assert record_two.is_complete is True

        print("PASS: December 14 became unverified.")
        print("PASS: December 15 remained verified.")

    finally:
        db.session.rollback()

    print("PASS: Test transaction rolled back.")
    print("SUCCESS: Original database state preserved.")