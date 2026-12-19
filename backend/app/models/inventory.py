from app import db


class Inventory(db.Model):

    __tablename__ = "inventory"

    inventory_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.product_id"),
        unique=True,
        nullable=False
    )

    current_stock = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    minimum_stock = db.Column(
        db.Integer,
        nullable=False
    )

    maximum_stock = db.Column(
        db.Integer,
        nullable=False
    )

    last_updated = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp()
    )

    # Relationship with Product
    product = db.relationship(
        "Product",
        back_populates="inventory"
    )

    def __repr__(self):
        return f"<Inventory Product ID: {self.product_id}>"