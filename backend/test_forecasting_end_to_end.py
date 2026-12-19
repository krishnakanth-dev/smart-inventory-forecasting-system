import os
from datetime import date, timedelta, datetime, time

from sqlalchemy import text

from app import create_app, db
from app.models import (
    Business,
    Product,
    Sale,
    Forecast,
    SalesDataCompleteness
)

from app.ml.train_model import train_models_for_business
from app.ml.model_manager import load_saved_model
from app.ml.forecast_storage import save_forecasts


app = create_app()

business_id = None
product_id = None

model_files = []

success = False

with app.app_context():

    try:
        # ------------------------------------------------
        # 1. SAFETY CHECK
        # ------------------------------------------------

        database = db.session.execute(
            text("SELECT DATABASE()")
        ).scalar()

        print("\nConnected database:", database)

        if database != "smart_inventory_test_db":
            raise RuntimeError(
                "SAFETY STOP: Test database required."
            )

        print("PASS: Test database confirmed.")

        # ------------------------------------------------
        # 2. CREATE SYNTHETIC BUSINESS
        # ------------------------------------------------

        business = Business(
            business_name="SIFS Synthetic Forecast Test",
            business_type="Synthetic Testing"
        )

        db.session.add(business)
        db.session.flush()

        business_id = business.business_id

        print("\nSynthetic business created:", business_id)

        # ------------------------------------------------
        # 3. CREATE SYNTHETIC PRODUCT
        # ------------------------------------------------

        yesterday = date.today() - timedelta(days=1)
        start_date = yesterday - timedelta(days=59)

        product = Product(
            business_id=business_id,
            product_name="Synthetic Test Product",
            category="Synthetic Testing",
            sku="SIFS-SYNTHETIC-001",
            unit_price=100,
            supplier_name="Test Supplier",
            supplier_lead_time=3,
            created_at=datetime.combine(
                start_date - timedelta(days=1),
                time.min
            )
        )

        db.session.add(product)
        db.session.flush()

        product_id = product.product_id

        print("Synthetic product created:", product_id)

        # ------------------------------------------------
        # 4. CREATE 60 VERIFIED DAYS AND SALES
        # ------------------------------------------------

        sales_count = 0

        for index in range(60):

            current_date = start_date + timedelta(days=index)

            # Confirm every date, including zero-sales days.
            completeness = SalesDataCompleteness(
                business_id=business_id,
                sales_date=current_date,
                is_complete=True
            )

            db.session.add(completeness)

            # Controlled synthetic demand pattern.
            quantity = (
                5
                + (index % 7)
                + (2 if current_date.weekday() >= 5 else 0)
            )

            # Some dates have confirmed zero sales.
            if index % 11 == 0:
                quantity = 0

            if quantity > 0:

                sale = Sale(
                    product_id=product_id,
                    quantity_sold=quantity,
                    unit_price=100,
                    sale_date=current_date
                )

                db.session.add(sale)
                sales_count += 1

        db.session.commit()

        print("\nVerified dates created: 60")
        print("Synthetic sales records:", sales_count)

        # ------------------------------------------------
        # 5. TRAIN MODEL USING VERIFIED DATA
        # ------------------------------------------------

        print("\nSTARTING VERIFIED MODEL TRAINING")
        print("=" * 55)

        trained_models = train_models_for_business(
            business_id
        )

        if not trained_models:
            raise RuntimeError(
                "No synthetic ML models were trained."
            )

        if len(trained_models) != 1:
            raise RuntimeError(
                "Unexpected number of trained models."
            )

        metadata = trained_models[0]

        if metadata.get("verified_data_pipeline") is not True:
            raise RuntimeError(
                "Verified-data provenance flag missing."
            )

        if metadata.get("data_version") != 3:
            raise RuntimeError(
                "Unexpected model data version."
            )

        print("\nPASS: Verified model trained and saved.")

        # ------------------------------------------------
        # 6. VERIFY MODEL LOADING
        # ------------------------------------------------

        model, loaded_metadata = load_saved_model(
            business_id,
            product_id
        )

        if loaded_metadata.get("verified_data_pipeline") is not True:
            raise RuntimeError(
                "Loaded model is not verified."
            )

        print("PASS: Verified model loaded successfully.")

        model_filename = (
            f"business_{business_id}_product_{product_id}"
        )

        model_files = [
            os.path.join(
                os.path.dirname(__file__),
                "app",
                "ml",
                "models",
                model_filename + ".joblib"
            ),
            os.path.join(
                os.path.dirname(__file__),
                "app",
                "ml",
                "models",
                model_filename + ".json"
            )
        ]

        # ------------------------------------------------
        # 7. GENERATE AND SAVE SEVEN FORECASTS
        # ------------------------------------------------

        print("\nGENERATING SEVEN-DAY FORECAST")
        print("=" * 55)

        forecasts = save_forecasts(
            business_id=business_id,
            product_id=product_id,
            forecast_days=7
        )

        if len(forecasts) != 7:
            raise RuntimeError(
                f"Expected 7 forecasts, received {len(forecasts)}."
            )

        print("PASS: Seven forecasts generated and saved.")

        # Verify forecast provenance.
        for forecast in forecasts:

            if forecast.data_source != "verified_ml":
                raise RuntimeError(
                    f"Incorrect forecast source: "
                    f"{forecast.data_source}"
                )

            if forecast.generated_at is None:
                raise RuntimeError(
                    "Forecast generation timestamp is missing."
                )

        print("PASS: All forecasts have verified_ml provenance.")
        print("PASS: All forecasts have generation timestamps.")

        # Verify records directly from the database.
        saved_count = Forecast.query.filter_by(
            product_id=product_id,
            data_source="verified_ml"
        ).count()

        if saved_count != 7:
            raise RuntimeError(
                f"Expected 7 verified forecasts in database, "
                f"found {saved_count}."
            )

        print("PASS: Database contains all 7 verified forecasts.")

        for forecast in forecasts:
            print(
                forecast.forecast_date,
                "|",
                forecast.model_name,
                "| Demand:",
                forecast.predicted_demand
            )

        success = True

    except Exception as error:

        print("\nTEST FAILED:")
        print(type(error).__name__, error)

        raise

    finally:

        # ------------------------------------------------
        # 8. CLEAN UP SYNTHETIC DATABASE RECORDS
        # ------------------------------------------------

        db.session.rollback()

        if business_id is not None:

            try:
                if product_id is not None:

                    Forecast.query.filter_by(
                        product_id=product_id
                    ).delete(synchronize_session=False)

                    Sale.query.filter_by(
                        product_id=product_id
                    ).delete(synchronize_session=False)

                SalesDataCompleteness.query.filter_by(
                    business_id=business_id
                ).delete(synchronize_session=False)

                if product_id is not None:
                    Product.query.filter_by(
                        product_id=product_id
                    ).delete(synchronize_session=False)

                Business.query.filter_by(
                    business_id=business_id
                ).delete(synchronize_session=False)

                db.session.commit()

                print("\nPASS: Synthetic database records cleaned.")

            except Exception as cleanup_error:

                db.session.rollback()

                print(
                    "\nCLEANUP ERROR:",
                    cleanup_error
                )

                raise

        # ------------------------------------------------
        # 9. REMOVE SYNTHETIC MODEL FILES
        # ------------------------------------------------

        for path in model_files:

            if os.path.exists(path):
                os.remove(path)

        if model_files:
            print("Synthetic model files cleaned.")

        db.session.remove()

        if success:
            print("\n" + "=" * 55)
            print("END-TO-END FORECASTING TEST PASSED")
            print("=" * 55)
