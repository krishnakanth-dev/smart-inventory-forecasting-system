from app import create_app, db
from sqlalchemy import text

from app.ml.train_model import train_models_for_business


app = create_app()

with app.app_context():

    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    print("Database:", database)

    assert database == "smart_inventory_test_db", (
        "STOP: Not connected to test database!"
    )

    try:
        result = train_models_for_business(5)

        print("WARNING: Training completed unexpectedly.")
        print("Result:", result)

    except Exception as error:

        print("Training correctly stopped or failed.")
        print(type(error).__name__ + ":", error)