from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from sqlalchemy import text
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from app.config import Config

# Initialize extensions
db = SQLAlchemy()
jwt = JWTManager()

# Login rate limiting
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="memory://"
)


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    limiter.init_app(app)

    # Enable frontend communication
    CORS(
        app,
        origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            app.config["FRONTEND_URL"]
        ]
    )

    # Import models after initializing db
    from app.models import (
        Business,
        User,
        Product,
        Inventory,
        Sale,
        Forecast,
        ReorderRecommendation,
        SalesImportBatch,
        SalesDataCompleteness,
        RevokedToken
    )
    # Reject revoked JWT access and refresh tokens
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        token_jti = jwt_payload["jti"]

        revoked_token = RevokedToken.query.filter_by(
            jti=token_jti
        ).first()

        return revoked_token is not None

    from app.routes.auth import auth_bp
    from app.routes.products import products_bp
    from app.routes.inventory import inventory_bp
    from app.routes.sales import sales_bp
    from app.routes.forecasts import forecasts_bp
    from app.routes.reorder import reorder_bp
    app.register_blueprint(
        auth_bp,
        url_prefix="/api/auth"
    )
    app.register_blueprint(products_bp, url_prefix="/api/products")
    app.register_blueprint(inventory_bp, url_prefix="/api/inventory")
    app.register_blueprint(sales_bp, url_prefix="/api/sales")
    app.register_blueprint(
    forecasts_bp,
    url_prefix="/api/forecasts"
)
    app.register_blueprint(
    reorder_bp,
    url_prefix="/api/reorder"
)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return {
            "status": "success",
            "message": "Smart Inventory Forecasting API is running!"
        }, 200

    # Diagnostic endpoints: development only
    if app.config["APP_ENV"] != "production":

        @app.route("/api/db-test", methods=["GET"])
        def database_test():
            try:
                result = db.session.execute(
                    text("SELECT DATABASE(), VERSION()")
                ).fetchone()

                return {
                    "status": "success",
                    "message": "SQLAlchemy connected to MySQL successfully!",
                    "database": result[0],
                    "mysql_version": result[1]
                }, 200

            except Exception as e:
                return {
                    "status": "error",
                    "message": "Database connection failed."
                }, 500

        @app.route("/api/model-test", methods=["GET"])
        def model_test():
            try:
                counts = {
                    "businesses": Business.query.count(),
                    "users": User.query.count(),
                    "products": Product.query.count(),
                    "inventory_records": Inventory.query.count(),
                    "sales": Sale.query.count(),
                    "forecasts": Forecast.query.count(),
                    "reorder_recommendations": ReorderRecommendation.query.count(),
                    "sales_import_batches": SalesImportBatch.query.count(),
                    "sales_data_completeness": SalesDataCompleteness.query.count()
                }

                return {
                    "status": "success",
                    "message": "All nine SQLAlchemy models are working!",
                    "counts": counts
                }, 200

            except Exception:
                return {
                    "status": "error",
                    "message": "Model diagnostic failed."
                }, 500

    return app
