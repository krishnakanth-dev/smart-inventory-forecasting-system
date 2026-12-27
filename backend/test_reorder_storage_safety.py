from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app import create_app
from app.services import reorder_storage


app = create_app()

with app.app_context():

    print("\nREORDER STORAGE SAFETY TEST")
    print("=" * 60)

    # -----------------------------------------
    # TEST 1: Zero recommended quantity
    # -----------------------------------------

    print("\nTEST 1: Zero recommended quantity")

    with (
        patch.object(reorder_storage.db.session, "commit") as mock_commit,
        patch.object(reorder_storage.db.session, "add") as mock_add
    ):

        result = reorder_storage.save_reorder_recommendation({
            "product_id": 999,
            "recommended_quantity": 0
        })

        assert result["saved"] is False
        assert result["recommended_quantity"] == 0

        mock_commit.assert_not_called()
        mock_add.assert_not_called()

    print("PASS: Zero quantity rejected.")
    print("PASS: No database write performed.")

    # -----------------------------------------
    # TEST 2: Create a new recommendation
    # -----------------------------------------

    print("\nTEST 2: Create new recommendation")

    saved_record = SimpleNamespace(
        recommendation_id=123,
        product_id=999,
        current_stock=20,
        predicted_demand=22.0,
        recommended_quantity=15,
        recommendation_status="pending"
    )

    mock_query = MagicMock()
    mock_query.filter_by.return_value.first.return_value = None

    mock_model = MagicMock(return_value=saved_record)
    mock_model.query = mock_query

    with (
        patch.object(reorder_storage, "ReorderRecommendation", mock_model),
        patch.object(reorder_storage.db.session, "add") as mock_add,
        patch.object(reorder_storage.db.session, "commit") as mock_commit
    ):

        result = reorder_storage.save_reorder_recommendation({
            "product_id": 999,
            "current_stock": 20,
            "predicted_demand": 22.0,
            "recommended_quantity": 15
        })

        mock_add.assert_called_once_with(saved_record)
        mock_commit.assert_called_once()

        assert result["saved"] is True
        assert result["recommendation_id"] == 123
        assert result["recommended_quantity"] == 15

    print("PASS: New recommendation created.")
    print("PASS: Database add and commit called.")
    print("PASS: Returned recommendation verified.")

    # -----------------------------------------
    # TEST 3: Update existing pending record
    # -----------------------------------------

    print("\nTEST 3: Update existing pending recommendation")

    existing_record = SimpleNamespace(
        recommendation_id=456,
        product_id=999,
        current_stock=20,
        predicted_demand=22.0,
        recommended_quantity=15,
        recommendation_status="pending"
    )

    mock_query = MagicMock()
    mock_query.filter_by.return_value.first.return_value = existing_record

    mock_model = MagicMock()
    mock_model.query = mock_query

    with (
        patch.object(reorder_storage, "ReorderRecommendation", mock_model),
        patch.object(reorder_storage.db.session, "add") as mock_add,
        patch.object(reorder_storage.db.session, "commit") as mock_commit
    ):

        result = reorder_storage.save_reorder_recommendation({
            "product_id": 999,
            "current_stock": 8,
            "predicted_demand": 30.0,
            "recommended_quantity": 25
        })

        assert existing_record.current_stock == 8
        assert existing_record.predicted_demand == 30.0
        assert existing_record.recommended_quantity == 25

        assert result["saved"] is True
        assert result["recommendation_id"] == 456
        assert result["recommended_quantity"] == 25

        mock_add.assert_not_called()
        mock_commit.assert_called_once()

    print("PASS: Existing recommendation updated.")
    print("PASS: No duplicate recommendation created.")
    print("PASS: Updated values verified.")

    # -----------------------------------------
    # TEST 4: Database commit failure
    # -----------------------------------------

    print("\nTEST 4: Database commit failure")

    failed_record = SimpleNamespace(
        recommendation_id=None,
        product_id=999,
        current_stock=10,
        predicted_demand=25.0,
        recommended_quantity=20,
        recommendation_status="pending"
    )

    mock_query = MagicMock()
    mock_query.filter_by.return_value.first.return_value = None

    mock_model = MagicMock(return_value=failed_record)
    mock_model.query = mock_query

    with (
        patch.object(reorder_storage, "ReorderRecommendation", mock_model),
        patch.object(reorder_storage.db.session, "add") as mock_add,
        patch.object(
            reorder_storage.db.session,
            "commit",
            side_effect=RuntimeError("Simulated database failure")
        ) as mock_commit,
        patch.object(reorder_storage.db.session, "rollback") as mock_rollback
    ):

        try:
            reorder_storage.save_reorder_recommendation({
                "product_id": 999,
                "current_stock": 10,
                "predicted_demand": 25.0,
                "recommended_quantity": 20
            })

            raise AssertionError(
                "Expected database commit failure was not raised."
            )

        except RuntimeError as error:
            assert str(error) == "Simulated database failure"

        mock_add.assert_called_once_with(failed_record)
        mock_commit.assert_called_once()
        mock_rollback.assert_called_once()

    print("PASS: Commit failure correctly detected.")
    print("PASS: Database rollback called.")

    # -----------------------------------------
    # FINAL RESULT
    # -----------------------------------------

    print("\n" + "=" * 60)
    print("SUCCESS: ALL FOUR REORDER STORAGE TESTS PASSED.")
    print("Database safety: All database operations mocked.")