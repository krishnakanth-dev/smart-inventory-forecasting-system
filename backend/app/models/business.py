from app import db


class Business(db.Model):

    __tablename__ = "businesses"

    business_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    business_name = db.Column(
        db.String(150),
        nullable=False
    )

    business_type = db.Column(
        db.String(100)
    )

    address = db.Column(
        db.String(255)
    )

    phone = db.Column(
        db.String(20)
    )

    email = db.Column(
        db.String(150)
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    # Relationship with users
    users = db.relationship(
        "User",
        back_populates="business"
    )

    products = db.relationship(
    "Product",
    back_populates="business"
    )

    def __repr__(self):
        return f"<Business {self.business_name}>"