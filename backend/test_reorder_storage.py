from app import create_app, db
from app.models import Inventory, ReorderRecommendation

from app.services.reorder_service import (
    calculate_reorder_recommendation
)

from app.services.reorder_storage import (
    save_reorder_recommendation
)


app = create_app()

with app.app_context():

    product_id = 1
    business_id = 1

    print("\nREORDER STORAGE TEST")
    print("=" * 45)

    inventory = Inventory.query.filter_by(
        product_id=product_id
    ).first()

    original_stock = inventory.current_stock

    existing = ReorderRecommendation.query.filter_by(
        product_id=product_id,
        recommendation_status="pending"
    ).first()

    if existing:
        raise RuntimeError(
            "A pending recommendation already exists. "
            "Clean up the previous test record first."
        )

    saved_record_id = None

    try:

        # 1. Simulate low stock
        inventory.current_stock = 20

        # 2. Calculate recommendation
        recommendation = calculate_reorder_recommendation(
            business_id=business_id,
            product_id=product_id
        )

        print("Product:", recommendation["product_name"])
        print("Simulated stock:", recommendation["current_stock"])
        print("Reorder point:", recommendation["reorder_point"])
        print(
            "Recommended quantity:",
            recommendation["recommended_quantity"]
        )

        # 3. Restore inventory without saving simulated stock
        db.session.rollback()

        restored_inventory = Inventory.query.filter_by(
            product_id=product_id
        ).first()

        print("\nINVENTORY RESTORATION")
        print("Original stock:", original_stock)
        print("Restored stock:", restored_inventory.current_stock)

        assert restored_inventory.current_stock == original_stock

        # 4. Save test recommendation
        saved = save_reorder_recommendation(recommendation)

        print("\nSAVED REORDER RECOMMENDATION")
        print("=" * 45)

        for key, value in saved.items():
            print(f"{key}: {value}")

        assert saved["saved"] is True

        assert (
            saved["recommended_quantity"]
            == recommendation["recommended_quantity"]
        )

        assert saved["recommended_quantity"] > 0

        saved_record_id = saved["recommendation_id"]

        print("\nFINAL VERIFICATION")
        print("Actual inventory:", restored_inventory.current_stock)
        print("Recommendation quantity:", saved["recommended_quantity"])

        print("\nTEST PASSED!")

    finally:

        # 5. Delete only the temporary test recommendation
        if saved_record_id is not None:

            test_record = ReorderRecommendation.query.get(
                saved_record_id
            )

            if test_record:
                db.session.delete(test_record)
                db.session.commit()

                print("\nTemporary test recommendation deleted.")

        # Ensure original stock remains unchanged
        db.session.rollback()
