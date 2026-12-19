from app import db


class User(db.Model):

    __tablename__ = "users"

    user_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    business_id = db.Column(
        db.Integer,
        db.ForeignKey("businesses.business_id"),
        nullable=False
    )

    full_name = db.Column(
        db.String(150),
        nullable=False
    )

    email = db.Column(
        db.String(255),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.Enum("owner", "manager", "staff"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    # Relationship with business
    business = db.relationship(
        "Business",
        back_populates="users"
    )

    def __repr__(self):
        return f"<User {self.email}>"