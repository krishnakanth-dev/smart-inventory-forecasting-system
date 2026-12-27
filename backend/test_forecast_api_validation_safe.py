from types import SimpleNamespace
from unittest.mock import MagicMock

from unittest.mock import patch
from sqlalchemy import text
from flask_jwt_extended import create_access_token

from app import create_app, db
from app.config import Config
from app.models import User, Product, Forecast



app = create_app()

with app.app_context():

    # 1. Database safety check
    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    print("Connected database:", database)

    if not Config.USE_TEST_DATABASE or database != Config.DB_NAME:
        raise RuntimeError("SAFETY STOP: Wrong database!")
    # Use an existing test user.
    user = User.query.order_by(User.user_id.asc()).first()

    if not user:
        raise RuntimeError("No test user found.")

    # Create a mocked product without inserting it into the database.
    product = SimpleNamespace(
        product_id=999999,
        product_name="Mock Forecast Test Product"
    )

    # Mock product queries used by both forecast endpoints.
    product_query = MagicMock()

    product_query.filter_by.return_value.first.return_value = product

    product_query.filter_by.return_value.order_by.return_value.all.return_value = [
        product
    ]

    print("Test user ID:", user.user_id)
    print("Test business ID:", user.business_id)
    print("Using mocked product:", product.product_name)

    token = create_access_token(
        identity=str(user.user_id)
    )

    client = app.test_client()

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    initial_count = Forecast.query.count()

    product_query_patch = patch.object(
        Product,
        "query",
        product_query
    )

    product_query_patch.start()

    print("\nINITIAL FORECAST RECORDS:", initial_count)

    # 2. Test accepted periods without database writes
    print("\nTESTING VALID FORECAST PERIODS")
    print("=" * 45)

    with patch(
        "app.routes.forecasts.save_forecasts",
        return_value=[]
    ) as mocked_save:

        for days in [7, 14, 30]:

            response = client.post(
                f"/api/forecasts/generate/{product.product_id}",
                json={"forecast_days": days},
                headers=headers
            )

            result = response.get_json()

            assert response.status_code == 200, (
                f"{days}-day request failed: {result}"
            )

            print(f"PASS: {days}-day period accepted.")

        assert mocked_save.call_count == 3

    # 3. Test invalid periods
    print("\nTESTING INVALID FORECAST PERIODS")
    print("=" * 45)

    invalid_values = [5, 10, 45, True, "7", 7.5]

    with patch(
        "app.routes.forecasts.save_forecasts"
    ) as mocked_save:

        for days in invalid_values:

            response = client.post(
                f"/api/forecasts/generate/{product.product_id}",
                json={"forecast_days": days},
                headers=headers
            )

            result = response.get_json()

            assert response.status_code == 400, (
                f"Invalid value {days!r} returned "
                f"HTTP {response.status_code}: {result}"
            )

            assert "forecast_days must be" in result["message"]

            print(f"PASS: Invalid value {days!r} rejected.")

        assert mocked_save.call_count == 0

    # 4. Test generate-all endpoint
    print("\nTESTING GENERATE-ALL ENDPOINT")
    print("=" * 45)

    with patch(
        "app.routes.forecasts.save_forecasts",
        return_value=[]
    ) as mocked_save:

        response = client.post(
            "/api/forecasts/generate-all",
            json={"forecast_days": 7},
            headers=headers
        )

        result = response.get_json()

        assert response.status_code == 200, result

        print("PASS: Valid generate-all period accepted.")

        assert mocked_save.call_count > 0

    with patch(
        "app.routes.forecasts.save_forecasts"
    ) as mocked_save:

        for days in [5, 10, 45, True, "7", 7.5]:

            response = client.post(
                "/api/forecasts/generate-all",
                json={"forecast_days": days},
                headers=headers
            )

            result = response.get_json()

            assert response.status_code == 400, (
                f"Invalid generate-all value {days!r}: {result}"
            )

            assert "forecast_days must be" in result["message"]

            print(f"PASS: Generate-all rejects {days!r}.")

        assert mocked_save.call_count == 0

    # 5. Confirm forecast records remain unchanged
    final_count = Forecast.query.count()

    print("\nINITIAL RECORDS:", initial_count)
    print("FINAL RECORDS:", final_count)

    assert initial_count == final_count, (
        "SAFETY FAILURE: Forecast record count changed!"
    )

    print("\nPASS: Forecast record count unchanged.")
    print("SUCCESS: Safe forecast API validation tests passed.")

    try:
        product_query_patch.stop()
    finally:
        db.session.remove()
