from app.ml.model_manager import load_saved_model

BUSINESS_ID = 120001

PRODUCTS = {
    1: "Rice",
    2: "Sugar",
    3: "Cooking Oil",
    4: "Milk",
    5: "Wheat Flour"
}

print("\nSAVED MODEL LOADING TEST")
print("=" * 60)

for product_id, product_name in PRODUCTS.items():

    print(f"\nTesting {product_name} (Product {product_id})")

    model, metadata = load_saved_model(
        BUSINESS_ID,
        product_id
    )

    assert metadata["verified_data_pipeline"] is True
    assert metadata["data_version"] == 3

    if metadata["model_type"] == "ml":
        assert model is not None
        print("PASS: ML model loaded successfully.")
    elif metadata["model_type"] == "baseline":
        assert model is None
        print("PASS: Baseline model metadata loaded successfully.")
    else:
        raise AssertionError("Unexpected model type.")

    print("Algorithm:", metadata["model_name"])
    print("Training records:", metadata["training_records"])

print("\nSUCCESS: All five saved models passed loading validation!")
