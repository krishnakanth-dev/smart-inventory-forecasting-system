from sqlalchemy import text

from app import create_app, db

from app.ml.train_model import train_models_for_business


app = create_app()

with app.app_context():

    # Safety check
    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    if database != "smart_inventory_test_db":
        raise RuntimeError(
            f"Wrong database: {database}. Training cancelled."
        )

    print("Connected database:", database)
    print("Training business ID: 5")

    # Train models
    results = train_models_for_business(5)

    print("\nMODEL TRAINING SUMMARY")
    print("=" * 50)

    for result in results:
        print(
            f"{result['product_name']} | "
            f"ID: {result['product_id']} | "
            f"Model: {result['model_name']} | "
            f"MAE: {result['MAE']} | "
            f"RMSE: {result['RMSE']}"
        )

    print("\nTotal models trained:", len(results))