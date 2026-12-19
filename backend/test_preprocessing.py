import pandas as pd

from app.ml.preprocessing import prepare_daily_demand


# Sample sales data
sales_data = pd.DataFrame([
    {
        "business_id": 1,
        "product_id": 1,
        "product_name": "Rice",
        "sale_date": "2026-12-01",
        "daily_demand": 2
    },
    {
        "business_id": 1,
        "product_id": 1,
        "product_name": "Rice",
        "sale_date": "2026-12-01",
        "daily_demand": 3
    },
    {
        "business_id": 1,
        "product_id": 1,
        "product_name": "Rice",
        "sale_date": "2026-12-03",
        "daily_demand": 4
    },
    {
        "business_id": 2,
        "product_id": 6,
        "product_name": "Wireless Mouse",
        "sale_date": "2026-12-02",
        "daily_demand": 1
    }
])


# Run preprocessing
processed_data = prepare_daily_demand(sales_data)


# Display results
print("\nPREPROCESSED DAILY DEMAND DATA")
print("--------------------------------")

print(processed_data.to_string(index=False))


# Test 1: Duplicate transactions should be aggregated
rice_day_1 = processed_data[
    (processed_data["product_id"] == 1) &
    (processed_data["date"] == pd.Timestamp("2026-12-01"))
]["demand"].iloc[0]

assert rice_day_1 == 5

print("\nTest 1 Passed: Duplicate sales aggregated.")


# Test 2: Missing date should have zero demand
rice_day_2 = processed_data[
    (processed_data["product_id"] == 1) &
    (processed_data["date"] == pd.Timestamp("2026-12-02"))
]["demand"].iloc[0]

assert rice_day_2 == 0

print("Test 2 Passed: Missing date filled with zero.")


# Test 3: Different businesses remain separate
assert len(processed_data[
    processed_data["business_id"] == 1
]) == 3

assert len(processed_data[
    processed_data["business_id"] == 2
]) == 1

print("Test 3 Passed: Business data remains separate.")


# Test 4: Total demand is preserved
assert processed_data["demand"].sum() == 10

print("Test 4 Passed: Total demand is preserved.")


print("\nAll preprocessing tests passed successfully!")