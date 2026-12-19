from datetime import date, timedelta

from sqlalchemy import text

from app import create_app, db
from app.models import SalesDataCompleteness
from app.ml.forecast_service import generate_forecast


app = create_app()

with app.app_context():

    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    if database != "smart_inventory_test_db":
        raise RuntimeError("SAFETY STOP: Wrong database!")

    business_id = 5
    product_id = 21

    yesterday = date.today() - timedelta(days=1)

    record = SalesDataCompleteness.query.filter_by(
        business_id=business_id,
        sales_date=yesterday
    ).first()

    if record is None or not record.is_complete:
        raise RuntimeError(
            "Expected an existing verified date for this test."
        )

    try:
        # Temporarily mark yesterday as unverified.
        record.is_complete = False
        db.session.flush()

        try:
            generate_forecast(
                business_id=business_id,
                product_id=product_id,
                forecast_days=7
            )

            raise AssertionError(
                "Forecast should have been rejected!"
            )

        except ValueError as error:

            if "has not been confirmed complete" in str(error):
                print("PASS: Unverified sales date rejected.")
                print("Message:", error)
            else:
                raise

    finally:
        # Restore original database state.
        db.session.rollback()

    restored_record = SalesDataCompleteness.query.filter_by(
        business_id=business_id,
        sales_date=yesterday
    ).first()

    assert restored_record.is_complete is True

    print("PASS: Original verification status preserved.")
    print("SUCCESS: Test completed safely.")