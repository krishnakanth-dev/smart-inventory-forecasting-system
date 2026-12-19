from app import db


class Forecast(db.Model):

    __tablename__ = "forecasts"

    forecast_id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.product_id"),
        nullable=False
    )

    model_name = db.Column(
        db.String(100),
        nullable=False
    )

    data_source = db.Column(
        db.String(40),
        nullable=False,
        default="legacy_unverified"
    )

    forecast_date = db.Column(
        db.Date,
        nullable=False
    )

    predicted_demand = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    generated_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    # Relationship with Product
    product = db.relationship(
        "Product",
        back_populates="forecasts"
    )

    def __repr__(self):
        return f"<Forecast {self.forecast_id}>"