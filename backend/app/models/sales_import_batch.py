from app import db


class SalesImportBatch(db.Model):

    __tablename__ = "sales_import_batches"

    __table_args__ = (
        db.UniqueConstraint(
            "business_id",
            "file_hash",
            name="uq_sales_import_business_hash"
        ),
    )

    batch_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    business_id = db.Column(
        db.Integer,
        db.ForeignKey("businesses.business_id"),
        nullable=False
    )

    file_hash = db.Column(
        db.String(64),
        nullable=False
    )

    imported_rows = db.Column(
        db.Integer,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    def __repr__(self):
        return f"<SalesImportBatch {self.batch_id}>"