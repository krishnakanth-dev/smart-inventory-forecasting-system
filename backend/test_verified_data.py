from app import create_app, db
from sqlalchemy import text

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
        # Temporarily mark December 15 as unverified.
        db.session.execute(
            text("""
                UPDATE sales_data_completeness
                SET is_complete = FALSE
                WHERE business_id = 5
                AND sales_date = '2026-12-15'
            """)
        )
        db.session.commit()

        sales = load_sales_data(5)

        try:
            prepare_verified_daily_demand(5, sales)
            print("ERROR: Unverified date was accepted!")

        except ValueError as error:
            print("SUCCESS: Unverified date rejected.")
            print("Message:", error)

    finally:
        # Restore the original test database status.
        db.session.execute(
            text("""
                UPDATE sales_data_completeness
                SET is_complete = TRUE
                WHERE business_id = 5
                AND sales_date = '2026-12-15'
            """)
        )
        db.session.commit()

        print("Original completeness status restored.")