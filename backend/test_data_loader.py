from app import create_app
from app.ml.data_loader import load_sales_data

app = create_app()

with app.app_context():

    # Business 1: Fresh Mart
    business_id = 5

    sales_data = load_sales_data(business_id)

    print("\nMYSQL SALES DATA")
    print("-------------------------------")
    print(sales_data.head(10).to_string(index=False))

    print("\nDATA SUMMARY")
    print("-------------------------------")

    print("Business ID:", business_id)
    print("Total daily records:", len(sales_data))

    if not sales_data.empty:
        print(
            "Products:",
            sales_data["product_id"].nunique()
        )

        print(
            "Total quantity sold:",
            sales_data["daily_demand"].sum()
        )

        assert (
            sales_data["business_id"] == business_id
        ).all()

        print("\nBusiness isolation test passed!")

    else:
        print("No sales records found.")
