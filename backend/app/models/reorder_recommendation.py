from app import db


class ReorderRecommendation(db.Model):

    __tablename__ = "reorder_recommendations"

    recommendation_id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.product_id"),
        nullable=False
    )

    current_stock = db.Column(
        db.Integer,
        nullable=False
    )

    predicted_demand = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    recommended_quantity = db.Column(
        db.Integer,
        nullable=False
    )

    recommendation_status = db.Column(
        db.Enum(
            "pending",
            "ordered",
            "completed",
            "dismissed"
        ),
        nullable=True,
        default="pending",
        server_default="pending"
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    # Relationship with Product
    product = db.relationship(
        "Product",
        back_populates="reorder_recommendations"
    )

    def __repr__(self):
        return f"<Recommendation {self.recommendation_id}>"