from sqlalchemy import text
from flask_jwt_extended import create_access_token

from app import create_app, db
from app.models import User, Product, Forecast


app = create_app()

with app.app_context():

    # Safety check
    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    print("Connected database:", database)

    if database != "smart_inventory_test_db":
        raise RuntimeError("SAFETY STOP: Wrong database!")

    business_id = 5

    user = User.query.filter_by(
        business_id=business_id
    ).first()

    product = Product.query.filter_by(
        business_id=business_id
    ).first()

    if not user or not product:
        raise RuntimeError("Test user or product not found.")

    token = create_access_token(
        identity=str(user.user_id)
    )

    client = app.test_client()

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    initial_count = Forecast.query.count()

    # Test individual product endpoint
    print("\nTESTING PRODUCT FORECAST API")
    print("=" * 45)

    for days in [7, 14, 30]:

        response = client.post(
            f"/api/forecasts/generate/{product.product_id}",
            json={"forecast_days": days},
            headers=headers
        )

        result = response.get_json()

        if response.status_code == 400 and (
            "forecast_days must be" in result.get("message", "")
        ):
            raise AssertionError(
                f"{days}-day request was incorrectly rejected."
            )

        print(
            f"{days}-day request: HTTP {response.status_code}"
        )
        print("Message:", result.get("message"))

    for days in [5, 10, 45]:

        response = client.post(
            f"/api/forecasts/generate/{product.product_id}",
            json={"forecast_days": days},
            headers=headers
        )

        result = response.get_json()

        assert response.status_code == 400
        assert "forecast_days must be" in result["message"]

        print(f"PASS: Invalid {days}-day request rejected.")

    # Test generate-all endpoint
    print("\nTESTING GENERATE-ALL API")
    print("=" * 45)

    response = client.post(
        "/api/forecasts/generate-all",
        json={"forecast_days": 10},
        headers=headers
    )

    result = response.get_json()

    assert response.status_code == 400
    assert "forecast_days must be" in result["message"]

    print("PASS: Generate-all rejects invalid periods.")

    # Verify no forecasts were permanently saved.
    final_count = Forecast.query.count()

    assert initial_count == final_count

    print("\nInitial forecast records:", initial_count)
    print("Final forecast records:", final_count)

    print("PASS: No forecast records were modified.")
    print("\nSUCCESS: Forecast API validation tests passed.")

    db.session.remove()