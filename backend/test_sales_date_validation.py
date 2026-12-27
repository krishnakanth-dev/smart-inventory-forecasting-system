import unittest
from datetime import date, timedelta

from app.routes.sales import validate_sales_import_date


class SalesDateValidationTests(unittest.TestCase):

    def test_past_date_allowed(self):
        past_date = date.today() - timedelta(days=1)

        result = validate_sales_import_date(
            past_date.isoformat()
        )

        self.assertEqual(result, past_date)

    def test_today_allowed(self):
        today = date.today()

        result = validate_sales_import_date(
            today.isoformat()
        )

        self.assertEqual(result, today)

    def test_future_date_rejected(self):
        future_date = date.today() + timedelta(days=1)

        with self.assertRaisesRegex(
            ValueError,
            "cannot be in the future"
        ):
            validate_sales_import_date(
                future_date.isoformat()
            )

    def test_invalid_date_rejected(self):
        with self.assertRaises(ValueError):
            validate_sales_import_date("invalid-date")

    def test_invalid_calendar_date_rejected(self):
        with self.assertRaises(ValueError):
            validate_sales_import_date("2026-02-30")


if __name__ == "__main__":
    unittest.main(verbosity=2)