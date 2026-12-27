from app import create_app
from app.services.reorder_service import calculate_reorder_recommendation


app = create_app()

with app.app_context():

    business_id = 5

    product_ids = [21, 22, 23, 24, 25]

    print("\nREORDER RECOMMENDATION RESULTS")
    print("=" * 65)

    for product_id in product_ids:

        try:
            result = calculate_reorder_recommendation(
                business_id=business_id,
                product_id=product_id
            )

            print(f"\nProduct: {result['product_name']}")
            print("-" * 40)

            for key, value in result.items():
                if key not in ["business_id", "product_id"]:
                    print(f"{key}: {value}")

        except Exception as error:
            print(f"\nProduct ID {product_id}: ERROR - {error}")