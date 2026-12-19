from app import create_app, db
from app.models import Inventory
from app.services.reorder_service import calculate_reorder_recommendation

app = create_app()

with app.app_context():

    inventory = Inventory.query.filter_by(product_id=1).first()

    original_stock = inventory.current_stock

    try:
        # Temporarily simulate low stock
        inventory.current_stock = 20

        result = calculate_reorder_recommendation(
            business_id=1,
            product_id=1
        )

        print("\nLOW STOCK REORDER TEST")
        print("=" * 45)

        print("Product:", result["product_name"])
        print("Simulated stock:", result["current_stock"])
        print("Reorder point:", result["reorder_point"])
        print("Recommended quantity:", result["recommended_quantity"])

    finally:
        # Restore original database state
        db.session.rollback()

        restored_inventory = Inventory.query.filter_by(
            product_id=1
        ).first()

        print("\nDATABASE RESTORATION")
        print("Original stock:", original_stock)
        print("Restored stock:", restored_inventory.current_stock)