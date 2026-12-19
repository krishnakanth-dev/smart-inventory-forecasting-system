from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from app import db
from app.models import (
    User,
    Product,
    Inventory,
    ReorderRecommendation
)
from app.services.reorder_service import (
    calculate_reorder_recommendation
)

from app.services.reorder_storage import (
    save_reorder_recommendation
)


reorder_bp = Blueprint("reorder", __name__)


def get_current_user():

    user_id = get_jwt_identity()

    return User.query.filter_by(
        user_id=int(user_id)
    ).first()


# ==========================================
# GENERATE REORDER RECOMMENDATION
# ==========================================

@reorder_bp.route(
    "/generate/<int:product_id>",
    methods=["POST"]
)
@jwt_required()
def generate_reorder_recommendation(product_id):

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    try:

        # 1. Verify product belongs to authenticated user's business
        product = Product.query.filter_by(
            product_id=product_id,
            business_id=user.business_id
        ).first()

        if not product:
            return jsonify({
                "status": "error",
                "message": "Product not found."
            }), 404

        # 2. Calculate reorder recommendation
        recommendation = calculate_reorder_recommendation(
            business_id=user.business_id,
            product_id=product_id
        )

        # 3. Save recommendation in database
        storage_result = save_reorder_recommendation(
            recommendation
        )

        # 4. Return response
        return jsonify({
            "status": "success",
            "message": "Reorder recommendation generated successfully.",
            "recommendation": recommendation,
            "storage": storage_result
        }), 200

    except ValueError as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except Exception:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "An unexpected error occurred while generating the reorder recommendation."
        }), 500


# ==========================================
# GET ALL REORDER RECOMMENDATIONS
# ==========================================

@reorder_bp.route("/", methods=["GET"])
@jwt_required()
def get_reorder_recommendations():

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    recommendations = (
        db.session.query(
            ReorderRecommendation,
            Product.product_name,
            Product.category,
            Inventory.current_stock,
            Inventory.maximum_stock,
            Product.supplier_lead_time
        )
        .join(
            Product,
            ReorderRecommendation.product_id == Product.product_id
        )
        .outerjoin(
            Inventory,
            Product.product_id == Inventory.product_id
        )
        .filter(
            Product.business_id == user.business_id
        )
        .order_by(
            ReorderRecommendation.created_at.desc()
        )
        .all()
    )

    result = []

    for (
        recommendation,
        product_name,
        category,
        current_stock,
        maximum_stock,
        supplier_lead_time
    ) in recommendations:

        result.append({
            "recommendation_id": recommendation.recommendation_id,
            "product_id": recommendation.product_id,
            "product_name": product_name,
            "category": category,

            "current_stock": current_stock,

            "stock_at_recommendation": recommendation.current_stock,

            "maximum_stock": maximum_stock,

            "supplier_lead_time": supplier_lead_time,

            "predicted_demand": float(
                recommendation.predicted_demand
            ),

            "recommended_quantity": recommendation.recommended_quantity,

            "recommendation_status": recommendation.recommendation_status,

            "created_at": (
                recommendation.created_at.isoformat()
                if recommendation.created_at
                else None
            )
        })

    return jsonify({
        "status": "success",
        "total_recommendations": len(result),
        "recommendations": result
    }), 200


# ==========================================
# GET SINGLE REORDER RECOMMENDATION
# ==========================================

@reorder_bp.route(
    "/<int:recommendation_id>",
    methods=["GET"]
)
@jwt_required()
def get_single_reorder_recommendation(recommendation_id):

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    result = (
        db.session.query(
            ReorderRecommendation,
            Product.product_name,
            Product.category,
            Inventory.current_stock,
            Inventory.maximum_stock,
            Product.supplier_lead_time
        )
        .join(
            Product,
            ReorderRecommendation.product_id == Product.product_id
        )
        .outerjoin(
            Inventory,
            Product.product_id == Inventory.product_id
        )
        .filter(
            ReorderRecommendation.recommendation_id == recommendation_id,
            Product.business_id == user.business_id
        )
        .first()
    )

    if not result:
        return jsonify({
            "status": "error",
            "message": "Reorder recommendation not found."
        }), 404

    (
        recommendation,
        product_name,
        category,
        current_stock,
        maximum_stock,
        supplier_lead_time
    ) = result

    return jsonify({
        "status": "success",
        "recommendation": {
            "recommendation_id": recommendation.recommendation_id,
            "product_id": recommendation.product_id,
            "product_name": product_name,
            "category": category,

            "current_stock": current_stock,

            "stock_at_recommendation": recommendation.current_stock,

            "maximum_stock": maximum_stock,

            "supplier_lead_time": supplier_lead_time,

            "predicted_demand": float(
                recommendation.predicted_demand
            ),

            "recommended_quantity": recommendation.recommended_quantity,

            "recommendation_status": recommendation.recommendation_status,

            "created_at": (
                recommendation.created_at.isoformat()
                if recommendation.created_at
                else None
            )
        }
    }), 200
# ==========================================
# UPDATE REORDER RECOMMENDATION STATUS
# ==========================================

@reorder_bp.route(
    "/<int:recommendation_id>/status",
    methods=["PATCH"]
)
@jwt_required()
def update_reorder_status(recommendation_id):

    user = get_current_user()

    if not user:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid JSON request body."
        }), 400

    new_status = data.get("recommendation_status")

    allowed_statuses = [
        "pending",
        "ordered",
        "completed",
        "dismissed"
    ]

    if not isinstance(new_status, str) or new_status not in allowed_statuses:
        return jsonify({
            "status": "error",
            "message": "Invalid recommendation status."
        }), 400

    result = (
        db.session.query(
            ReorderRecommendation,
            Product.product_id
        )
        .join(
            Product,
            ReorderRecommendation.product_id == Product.product_id
        )
        .filter(
            ReorderRecommendation.recommendation_id == recommendation_id,
            Product.business_id == user.business_id
        )
        .first()
    )

    if not result:
        return jsonify({
            "status": "error",
            "message": "Reorder recommendation not found."
        }), 404

    recommendation, product_id = result

    try:

        recommendation.recommendation_status = new_status

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Reorder recommendation status updated successfully.",
            "recommendation_id": recommendation.recommendation_id,
            "product_id": product_id,
            "recommendation_status": recommendation.recommendation_status
        }), 200

    except Exception:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to update recommendation status."
        }), 500
