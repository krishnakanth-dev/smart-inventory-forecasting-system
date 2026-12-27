from app import create_app, db
from sqlalchemy import text

app = create_app()

with app.app_context():

    # Safety checks: refuse to connect unless the test database is selected.
    if not app.config.get("USE_TEST_DATABASE"):
        raise RuntimeError("SAFETY ERROR: Test database is not enabled.")

    expected_database = "smart_inventory_test_db"

    if app.config.get("DB_NAME") != expected_database:
        raise RuntimeError("SAFETY ERROR: Unexpected database selected.")

    result = db.session.execute(
        text("SELECT DATABASE(), VERSION()")
    ).fetchone()

    print("Database Connected Successfully!")
    print("Database:", result[0])
    print("MySQL Version:", result[1])

    if result[0] != expected_database:
        raise RuntimeError("SAFETY ERROR: Connected to an unexpected database.")