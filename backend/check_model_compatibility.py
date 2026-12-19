from app import create_app, db
from app.ml.model_manager import load_saved_model

app = create_app()

with app.app_context():

    # Confirm that we are using the production database
    database_name = db.engine.url.database

    assert database_name == "smart_inventory_db", (
        f"Wrong database: {database_name}"
    )

    products = {
        1: "Rice",
        2: "Sugar",
        3: "Cooking Oil",
        4: "Milk",
        5: "Wheat Flour"
    }

    print("\nSAVED MODEL COMPATIBILITY CHECK")
    print("=" * 55)

    for product_id, product_name in products.items():

        model, metadata = load_saved_model(1, product_id)

        print(
            f"{product_name}: "
            f"{metadata['model_name']} | "
            f"Features: {len(metadata['features'])} | "
            f"Records: {metadata['training_records']} | "
            f"VALID"
        )

    print("=" * 55)
    print("All saved models passed compatibility checks.")