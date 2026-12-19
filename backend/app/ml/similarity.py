from decimal import Decimal

from app.models import Product


def find_similar_products(
    business_id,
    product_id,
    max_price_difference=0.30,
    max_results=5
):
    """
    Find products similar to the requested product.

    Matching conditions:
    1. Same business.
    2. Same non-empty category.
    3. Selling price within the allowed difference.
    4. Exclude the requested product.

    Products are ranked by price similarity.
    """

    # Validate configuration
    if not 0 <= max_price_difference <= 1:
        raise ValueError(
            "max_price_difference must be between 0 and 1."
        )

    if max_results <= 0:
        raise ValueError(
            "max_results must be greater than zero."
        )

    # 1. Retrieve the requested product
    target_product = Product.query.filter_by(
        business_id=business_id,
        product_id=product_id
    ).first()

    if target_product is None:
        raise ValueError(
            "Product not found in this business."
        )

    # 2. Check category
    if (
        not target_product.category
        or not target_product.category.strip()
    ):
        return []

    # 3. Check selling price
    target_price = Decimal(str(target_product.unit_price))

    if target_price <= 0:
        return []

    price_tolerance = Decimal(str(max_price_difference))

    minimum_price = target_price * (1 - price_tolerance)
    maximum_price = target_price * (1 + price_tolerance)

    # 4. Retrieve matching products
    candidates = Product.query.filter(
        Product.business_id == business_id,
        Product.product_id != product_id,
        Product.category == target_product.category,
        Product.unit_price >= minimum_price,
        Product.unit_price <= maximum_price
    ).all()

    # 5. Rank products by closest selling price
    candidates.sort(
        key=lambda product: (
            abs(
                Decimal(str(product.unit_price)) - target_price
            ) / target_price,
            product.product_id
        )
    )

    # 6. Return the closest matches
    return candidates[:max_results]