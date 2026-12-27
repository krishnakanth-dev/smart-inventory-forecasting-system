from app.ml.model_manager import load_saved_model


BUSINESS_ID = 5

PRODUCTS = {
    21: "Shirt A",
    22: "Shirt B",
    23: "Shirt C"
}


def test_legacy_models_are_rejected():

    print("\nLEGACY MODEL SAFETY TEST")
    print("=" * 60)

    for product_id, product_name in PRODUCTS.items():

        print(f"\nTesting {product_name} (Product {product_id})")

        try:
            load_saved_model(BUSINESS_ID, product_id)

        except ValueError as error:

            assert "not trained using the verified-data pipeline" in str(error), (
                f"Unexpected rejection reason: {error}"
            )

            print("PASS: Legacy model correctly rejected.")

        else:
            raise AssertionError(
                f"Unsafe legacy model accepted: {product_name}"
            )

    print("\nSUCCESS: All legacy models correctly rejected!")


if __name__ == "__main__":
    test_legacy_models_are_rejected()
