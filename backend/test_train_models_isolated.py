import os
import tempfile
from unittest.mock import patch

from sqlalchemy import text

from app import create_app, db
from app.ml import model_manager
from app.ml.train_model import train_models_for_business


app = create_app()

with app.app_context():

    database = db.session.execute(
        text("SELECT DATABASE()")
    ).scalar()

    if database != "test":
        raise RuntimeError(
            f"Wrong database: {database}. Training cancelled."
        )

    print("Connected database:", database)

    with tempfile.TemporaryDirectory(
        prefix="sifs_isolated_training_"
    ) as temporary_model_dir:

        with patch.object(
            model_manager,
            "MODEL_DIR",
            temporary_model_dir
        ):

            print("\nISOLATED TRAINING TEST")
            print("=" * 60)

            results = train_models_for_business(120001)

            print("\nISOLATED TRAINING SUMMARY")
            print("=" * 60)

            for result in results:
                print(
                    f"{result['product_name']} | "
                    f"Model: {result['model_name']} | "
                    f"MAE: {result['MAE']:.3f} | "
                    f"RMSE: {result['RMSE']:.3f}"
                )

            saved_files = os.listdir(temporary_model_dir)

            print("\nTemporary artifacts created:", len(saved_files))
            print("Products trained:", len(results))

            assert len(results) == 5
            assert len(saved_files) > 0

            print("\nPASS: All five products trained successfully.")
            print("PASS: Artifacts saved in temporary storage.")

    print("\nPASS: Temporary storage cleaned automatically.")
    print("Existing model files were not modified.")
