from datetime import date, timedelta

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from sqlalchemy import func

from app import db
from app.models import (
    User,
    Product,
    Sale,
    Forecast,
    SalesDataCompleteness
)

from app.ml.forecast_storage import save_forecasts


forecasts_bp = Blueprint("forecasts", __name__)

# --------------------------------------------------
# GET: Check verified sales-data readiness
# --------------------------------------------------

@forecasts_bp.route("/readiness", methods=["GET"])
@jwt_required()
def get_forecasting_readiness():

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    yesterday = date.today() - timedelta(days=1)

    minimum_required_days = 35

    # Retrieve verified dates for this business.
    records = SalesDataCompleteness.query.filter(
        SalesDataCompleteness.business_id == user.business_id,
        SalesDataCompleteness.is_complete.is_(True),
        SalesDataCompleteness.sales_date <= yesterday
    ).all()

    verified_dates = {
        record.sales_date for record in records
    }

    yesterday_verified = yesterday in verified_dates

    # Find the latest consecutive verified date range.
    consecutive_start = yesterday

    while (
        consecutive_start - timedelta(days=1)
        in verified_dates
    ):
        consecutive_start -= timedelta(days=1)

    consecutive_days = (
        (yesterday - consecutive_start).days + 1
        if yesterday_verified
        else 0
    )

    products = Product.query.filter_by(
        business_id=user.business_id
    ).order_by(Product.product_id.asc()).all()

    product_results = []

    # Find the earliest sale date for each product within
    # the latest consecutive verified business period.
    historical_sales = {}

    if yesterday_verified:
        sales_start_dates = (
            db.session.query(
                Sale.product_id,
                func.min(Sale.sale_date).label("first_sale_date")
            )
            .join(
                Product,
                Product.product_id == Sale.product_id
            )
            .filter(
                Product.business_id == user.business_id,
                Sale.sale_date >= consecutive_start,
                Sale.sale_date <= yesterday
            )
            .group_by(Sale.product_id)
            .all()
        )

        historical_sales = {
            row.product_id: row.first_sale_date
            for row in sales_start_dates
        }

    for product in products:

        product_created_date = (
            product.created_at.date()
            if product.created_at is not None
            else consecutive_start
        )

        earliest_sale_date = historical_sales.get(
            product.product_id
        )

        if earliest_sale_date is not None:
            product_start_date = max(
                consecutive_start,
                min(
                    product_created_date,
                    earliest_sale_date
                )
            )
        else:
            product_start_date = max(
                consecutive_start,
                product_created_date
            )

        product_verified_days = (
            max(0, (yesterday - product_start_date).days + 1)
            if yesterday_verified
            else 0
        )

        estimated_feature_records = max(
            0,
            product_verified_days - 14
        )

        product_ready = (
            yesterday_verified
            and product_verified_days >= minimum_required_days
        )

        if not yesterday_verified:
            message = "Confirm yesterday's sales data first."

        elif product_verified_days < minimum_required_days:
            message = (
                f"{minimum_required_days - product_verified_days} "
                "more consecutive verified days are needed."
            )

        else:
            message = "Minimum verified history requirement met."

        product_results.append({
            "product_id": product.product_id,
            "product_name": product.product_name,
            "verified_days": product_verified_days,
            "estimated_feature_records": estimated_feature_records,
            "is_ready": product_ready,
            "message": message
        })

    all_products_ready = (
        len(product_results) > 0
        and all(item["is_ready"] for item in product_results)
    )

    if not products:
        readiness_message = "Add products before generating forecasts."

    elif not yesterday_verified:
        readiness_message = (
            f"Sales data for {yesterday.isoformat()} "
            "has not been confirmed complete."
        )

    elif all_products_ready:
        readiness_message = (
            "All products meet the minimum verified "
            "sales-history requirement."
        )

    else:
        readiness_message = (
            "More consecutive verified sales history is needed "
            "for some products."
        )

    return jsonify({
        "status": "success",
        "business_id": user.business_id,
        "yesterday": yesterday.isoformat(),
        "yesterday_verified": yesterday_verified,
        "latest_consecutive_start": (
            consecutive_start.isoformat()
            if yesterday_verified else None
        ),
        "consecutive_verified_days": consecutive_days,
        "minimum_required_days": minimum_required_days,
        "total_products": len(products),
        "ready_products": sum(
            1 for item in product_results if item["is_ready"]
        ),
        "is_ready": all_products_ready,
        "message": readiness_message,
        "products": product_results
    }), 200

def get_current_user():
    user_id = get_jwt_identity()

    return User.query.filter_by(
        user_id=int(user_id)
    ).first()


# --------------------------------------------------
# POST: Generate and save forecasts for a product
# --------------------------------------------------

@forecasts_bp.route("/generate/<int:product_id>", methods=["POST"])
@jwt_required()
def generate_product_forecasts(product_id):

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    # Verify that the product belongs to this business
    product = Product.query.filter_by(
        product_id=product_id,
        business_id=user.business_id
    ).first()

    if not product:
        return jsonify({
            "status": "error",
            "message": "Product not found."
        }), 404

    # Read forecast_days from request
    data = request.get_json(silent=True) or {}

    forecast_days = data.get("forecast_days", 7)

    if (
    isinstance(forecast_days, bool)
    or not isinstance(forecast_days, int)
    or forecast_days not in [7, 14, 30]
    ):
        return jsonify({
            "status": "error",
            "message":"forecast_days must be 7, 14, or 30."
        }), 400

    try:

        saved_forecasts = save_forecasts(
            business_id=user.business_id,
            product_id=product_id,
            forecast_days=forecast_days
        )

        return jsonify({
            "status": "success",
            "message": "Forecasts generated and saved successfully.",
            "product_id": product_id,
            "product_name": product.product_name,
            "forecast_days": len(saved_forecasts),
            "forecasts": [
                {
                    "forecast_date": item.forecast_date.isoformat(),
                    "predicted_demand": float(item.predicted_demand),
                    "model_name": item.model_name,
                    "data_source": item.data_source
                }
                for item in saved_forecasts
            ]
        }), 200

    except (ValueError, FileNotFoundError) as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except Exception:

        return jsonify({
            "status": "error",
            "message": "Unable to generate forecasts."
        }), 500


# --------------------------------------------------
# POST: Generate forecasts for all business products
# --------------------------------------------------

@forecasts_bp.route("/generate-all", methods=["POST"])
@jwt_required()
def generate_all_forecasts():

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    # Read forecast_days from request
    data = request.get_json(silent=True) or {}

    forecast_days = data.get("forecast_days", 7)

    if (
    isinstance(forecast_days, bool)
    or not isinstance(forecast_days, int)
    or forecast_days not in [7, 14, 30]
    ):
        return jsonify({
            "status": "error",
            "message": "forecast_days must be 7, 14, or 30."
        }), 400

    # Retrieve all products belonging to this business
    products = Product.query.filter_by(
        business_id=user.business_id
    ).order_by(Product.product_id.asc()).all()

    if not products:
        return jsonify({
            "status": "error",
            "message": "No products found for this business."
        }), 404

    successful_products = []
    failed_products = []

    # Generate forecasts separately for each product
    for product in products:

        try:
            saved_forecasts = save_forecasts(
                business_id=user.business_id,
                product_id=product.product_id,
                forecast_days=forecast_days
            )

            successful_products.append({
                "product_id": product.product_id,
                "product_name": product.product_name,
                "forecast_days": len(saved_forecasts)
            })

        except Exception as error:

            failed_products.append({
                "product_id": product.product_id,
                "product_name": product.product_name,
                "message": str(error)
            })

    # Determine final status
    if successful_products and failed_products:
        status = "partial_success"
        message = "Forecasts generated for some products. Some products could not be forecasted."

    elif successful_products:
        status = "success"
        message = "Forecasts generated successfully for all products."

    else:
        status = "error"
        message = "Unable to generate forecasts for any product."

    return jsonify({
        "status": status,
        "message": message,
        "total_products": len(products),
        "successful_products": len(successful_products),
        "failed_products": len(failed_products),
        "forecast_days": forecast_days,
        "results": successful_products,
        "errors": failed_products
    }), 200


# --------------------------------------------------
# GET: Retrieve all forecasts for the user's business
# --------------------------------------------------


@forecasts_bp.route("/", methods=["GET"])
@jwt_required()
def get_all_forecasts():

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    forecasts = (
        Forecast.query
        .join(Product, Forecast.product_id == Product.product_id)
        .filter(Product.business_id == user.business_id)
        .order_by(
            Forecast.forecast_date.asc(),
            Forecast.product_id.asc(),
            Forecast.generated_at.desc(),
            Forecast.forecast_id.desc()
        )
        .all()
    )

    return jsonify({
        "status": "success",
        "total_forecasts": len(forecasts),
        "forecasts": [
            {
                "forecast_id": item.forecast_id,
                "product_id": item.product_id,
                "product_name": item.product.product_name,
                "model_name": item.model_name,
                "data_source": item.data_source,
                "forecast_date": item.forecast_date.isoformat(),
                "predicted_demand": float(item.predicted_demand),
                "generated_at": (
                    item.generated_at.isoformat()
                    if item.generated_at else None
                )
            }
            for item in forecasts
        ]
    }), 200


# --------------------------------------------------
# GET: Retrieve forecasts for one product
# --------------------------------------------------

@forecasts_bp.route("/<int:product_id>", methods=["GET"])
@jwt_required()
def get_product_forecasts(product_id):

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    # Verify product ownership
    product = Product.query.filter_by(
        product_id=product_id,
        business_id=user.business_id
    ).first()

    if not product:
        return jsonify({
            "status": "error",
            "message": "Product not found."
        }), 404

    forecasts = Forecast.query.filter_by(
        product_id=product_id
    ).order_by(
        Forecast.forecast_date.asc()
    ).all()

    return jsonify({
        "status": "success",
        "product_id": product_id,
        "product_name": product.product_name,
        "total_forecasts": len(forecasts),
        "forecasts": [
            {
                "forecast_id": item.forecast_id,
                "model_name": item.model_name,
                "data_source": item.data_source,
                "forecast_date": item.forecast_date.isoformat(),
                "predicted_demand": float(item.predicted_demand)
            }
            for item in forecasts
        ]
    }), 200