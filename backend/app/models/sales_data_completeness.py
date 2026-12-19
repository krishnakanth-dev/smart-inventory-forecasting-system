from app import db


class SalesDataCompleteness(db.Model):

    __tablename__ = "sales_data_completeness"

    completeness_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    business_id = db.Column(
        db.Integer,
        db.ForeignKey("businesses.business_id"),
        nullable=False
    )

    sales_date = db.Column(
        db.Date,
        nullable=False
    )

    is_complete = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    updated_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp(),
        onupdate=db.func.current_timestamp()
    )

    __table_args__ = (
        db.UniqueConstraint(
            "business_id",
            "sales_date",
            name="uq_business_sales_date"
        ),
    )

    def __repr__(self):
        return (
            f"<SalesDataCompleteness "
            f"{self.business_id} - {self.sales_date}>"
        )