from app import db


class RevokedToken(db.Model):

    __tablename__ = "revoked_tokens"

    jti = db.Column(
        db.String(36),
        primary_key=True
    )

    token_type = db.Column(
        db.String(20),
        nullable=False
    )

    revoked_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp(),
        nullable=False
    )

    def __repr__(self):
        return f"<RevokedToken {self.jti}>"