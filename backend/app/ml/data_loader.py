import pandas as pd
from sqlalchemy import func

from app import db
from app.models import Product, Sale


def load_sales_data(business_id):
    """
    Fetch historical daily sales for a specific business.

    Multiple sales of the same product on the same date
    are combined into one daily demand value.
    """

    sales_query = (
        db.session.query(
            Product.business_id,
            Product.product_id,
            Product.product_name,
            Sale.sale_date,
            func.sum(Sale.quantity_sold).label("daily_demand")
        )
        .join(Sale, Sale.product_id == Product.product_id)
        .filter(Product.business_id == business_id)
        .group_by(
            Product.business_id,
            Product.product_id,
            Product.product_name,
            Sale.sale_date
        )
        .order_by(
            Product.product_id,
            Sale.sale_date
        )
    )

    results = sales_query.all()

    columns = [
        "business_id",
        "product_id",
        "product_name",
        "sale_date",
        "daily_demand"
    ]

    return pd.DataFrame(results, columns=columns)

def load_similar_products_sales(business_id, product_ids):
    """
    Load historical daily sales for selected similar products.

    Only retrieves sales belonging to the specified business.
    Multiple transactions on the same day are aggregated.
    """

    if not product_ids:
        return pd.DataFrame(
            columns=[
                "business_id",
                "product_id",
                "product_name",
                "sale_date",
                "daily_demand"
            ]
        )

    sales_query = (
        db.session.query(
            Product.business_id,
            Product.product_id,
            Product.product_name,
            Sale.sale_date,
            func.sum(Sale.quantity_sold).label("daily_demand")
        )
        .join(
            Sale,
            Sale.product_id == Product.product_id
        )
        .filter(
            Product.business_id == business_id,
            Product.product_id.in_(product_ids)
        )
        .group_by(
            Product.business_id,
            Product.product_id,
            Product.product_name,
            Sale.sale_date
        )
        .order_by(
            Product.product_id,
            Sale.sale_date
        )
    )

    results = sales_query.all()

    columns = [
        "business_id",
        "product_id",
        "product_name",
        "sale_date",
        "daily_demand"
    ]

    return pd.DataFrame(results, columns=columns)