from app import db


class Product(db.Model):

    __tablename__ = "products"

    __table_args__ = (
        db.UniqueConstraint(
            "business_id",
            "sku",
            name="uq_products_business_sku"
        ),
    )

    product_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    business_id = db.Column(
        db.Integer,
        db.ForeignKey("businesses.business_id"),
        nullable=False
    )

    product_name = db.Column(
        db.String(150),
        nullable=False
    )

    category = db.Column(
        db.String(100)
    )

    sku = db.Column(
        db.String(100),
        nullable=False
    )

    unit_price = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    supplier_name = db.Column(
        db.String(150)
    )

    supplier_lead_time = db.Column(
        db.Integer
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    # Relationship with Business
    business = db.relationship(
        "Business",
        back_populates="products"
    )

    # One-to-one relationship with Inventory
    inventory = db.relationship(
        "Inventory",
        back_populates="product",
        uselist=False
    )

    # Relationship with Sales
    sales = db.relationship(
        "Sale",
        back_populates="product"
    )

    # Relationship with Forecasts
    forecasts = db.relationship(
        "Forecast",
        back_populates="product"
    )

    # Relationship with Reorder Recommendations
    reorder_recommendations = db.relationship(
        "ReorderRecommendation",
        back_populates="product"
    )

    def __repr__(self):
        return f"<Product {self.product_name}>"