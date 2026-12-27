import unittest
from unittest.mock import patch

from app import create_app, db
from app.ml.forecast_storage import save_forecasts


class ForecastStorageSafetyTests(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app_context = self.app.app_context()
        self.app_context.push()

    def tearDown(self):
        db.session.remove()
        self.app_context.pop()

    def test_failed_generation_does_not_modify_database(self):

        with (
            patch(
                "app.ml.forecast_storage.generate_forecast",
                side_effect=ValueError(
                    "Insufficient verified historical demand."
                )
            ) as generate,
            patch(
                "app.ml.forecast_storage.db.session.add"
            ) as add,
            patch(
                "app.ml.forecast_storage.db.session.commit"
            ) as commit,
            patch(
                "app.ml.forecast_storage.db.session.rollback"
            ) as rollback
        ):

            with self.assertRaises(ValueError):
                save_forecasts(
                    business_id=999,
                    product_id=999,
                    forecast_days=7
                )

            generate.assert_called_once_with(
                business_id=999,
                product_id=999,
                forecast_days=7
            )

            add.assert_not_called()
            commit.assert_not_called()
            rollback.assert_not_called()

        print(
            "PASS: Failed forecast generation caused no database writes."
        )


if __name__ == "__main__":
    unittest.main()