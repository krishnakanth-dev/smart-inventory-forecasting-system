from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Inventory, Product, User

inventory_bp = Blueprint("inventory", __name__)


# =====================================
# HELPER: GET AUTHENTICATED USER
# =====================================

def get_current_user():

    user_id = get_jwt_identity()

    return User.query.filter_by(
        user_id=int(user_id)
    ).first()


# =====================================
# 1. GET ALL INVENTORY
# =====================================

@inventory_bp.route("/", methods=["GET"])
@jwt_required()
def get_inventory():

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    inventory_records = (
        Inventory.query
        .join(Product)
        .filter(Product.business_id == user.business_id)
        .order_by(Inventory.inventory_id.desc())
        .all()
    )

    inventory_list = []

    for item in inventory_records:

        inventory_list.append({
            "inventory_id": item.inventory_id,
            "product_id": item.product_id,
            "product_name": item.product.product_name,
            "current_stock": item.current_stock,
            "minimum_stock": item.minimum_stock,
            "maximum_stock": item.maximum_stock,
            "last_updated": (
                item.last_updated.isoformat()
                if item.last_updated else None
            )
        })

    return jsonify({
        "status": "success",
        "total_records": len(inventory_list),
        "inventory": inventory_list
    }), 200


# =====================================
# 2. ADD INVENTORY RECORD
# =====================================

@inventory_bp.route("/", methods=["POST"])
@jwt_required()
def add_inventory():

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Request body must contain valid JSON."
        }), 400

    product_id = data.get("product_id")
    current_stock = data.get("current_stock")
    minimum_stock = data.get("minimum_stock")
    maximum_stock = data.get("maximum_stock")

    # Validate required fields
    if any(
        value is None
        for value in [
            product_id,
            current_stock,
            minimum_stock,
            maximum_stock
        ]
    ):
        return jsonify({
            "status": "error",
            "message": "All inventory fields are required."
        }), 400

    # Validate integer values
    values = [
        product_id,
        current_stock,
        minimum_stock,
        maximum_stock
    ]

    if any(type(value) is not int for value in values):
        return jsonify({
            "status": "error",
            "message": "Inventory values must be integers."
        }), 400

    # Validate positive product ID and non-negative stock
    if product_id <= 0:
        return jsonify({
            "status": "error",
            "message": "Invalid product ID."
        }), 400

    if any(value < 0 for value in [
        current_stock,
        minimum_stock,
        maximum_stock
    ]):
        return jsonify({
            "status": "error",
            "message": "Stock values cannot be negative."
        }), 400

    # Validate minimum and maximum stock
    if minimum_stock > maximum_stock:
        return jsonify({
            "status": "error",
            "message": "Minimum stock cannot exceed maximum stock."
        }), 400

    # Check product ownership
    product = Product.query.filter_by(
        product_id=product_id,
        business_id=user.business_id
    ).first()

    if product is None:
        return jsonify({
            "status": "error",
            "message": "Product not found in your business."
        }), 404

    # Check whether inventory already exists
    existing_inventory = Inventory.query.filter_by(
        product_id=product_id
    ).first()

    if existing_inventory:
        return jsonify({
            "status": "error",
            "message": "Inventory record already exists for this product."
        }), 409

    new_inventory = Inventory(
        product_id=product_id,
        current_stock=current_stock,
        minimum_stock=minimum_stock,
        maximum_stock=maximum_stock
    )

    try:

        db.session.add(new_inventory)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Inventory record created successfully!",
            "inventory": {
                "inventory_id": new_inventory.inventory_id,
                "product_id": new_inventory.product_id,
                "product_name": product.product_name,
                "current_stock": new_inventory.current_stock,
                "minimum_stock": new_inventory.minimum_stock,
                "maximum_stock": new_inventory.maximum_stock
            }
        }), 201

    except IntegrityError:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Inventory record already exists or violates a database constraint."
        }), 409

    except Exception:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to create inventory record."
        }), 500

@inventory_bp.route("/<int:product_id>", methods=["PUT"])
@jwt_required()
def update_inventory(product_id):

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid JSON data"
        }), 400

    # Fields that can be updated
    allowed_fields = [
        "current_stock",
        "minimum_stock",
        "maximum_stock"
    ]

    # Check whether at least one valid field is provided
    if not any(field in data for field in allowed_fields):
        return jsonify({
            "status": "error",
            "message": "Provide at least one field to update"
        }), 400

    # Find inventory belonging to the authenticated user's business
    inventory = (
        Inventory.query
        .join(Product)
        .filter(
            Inventory.product_id == product_id,
            Product.business_id == user.business_id
        )
        .first()
    )

    if inventory is None:
        return jsonify({
            "status": "error",
            "message": "Inventory record not found"
        }), 404

    # Validate and update supplied fields
    for field in allowed_fields:

        if field in data:

            value = data[field]

            if type(value) is not int:
                return jsonify({
                    "status": "error",
                    "message": f"{field} must be an integer"
                }), 400

            if value < 0:
                return jsonify({
                    "status": "error",
                    "message": f"{field} cannot be negative"
                }), 400

            setattr(inventory, field, value)

    # Validate stock thresholds after applying updates
    if inventory.minimum_stock > inventory.maximum_stock:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Minimum stock cannot exceed maximum stock"
        }), 400

    try:
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Inventory updated successfully!",
            "inventory": {
                "inventory_id": inventory.inventory_id,
                "product_id": inventory.product_id,
                "product_name": inventory.product.product_name,
                "current_stock": inventory.current_stock,
                "minimum_stock": inventory.minimum_stock,
                "maximum_stock": inventory.maximum_stock
            }
        }), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Failed to update inventory"
        }), 500

@inventory_bp.route("/alerts", methods=["GET"])
@jwt_required()
def get_low_stock_alerts():

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 404

    # Find inventory records where current stock
    # is less than or equal to minimum stock
    low_stock_records = (
        Inventory.query
        .join(Product)
        .filter(
            Product.business_id == user.business_id,
            Inventory.current_stock <= Inventory.minimum_stock
        )
        .order_by(Inventory.current_stock.asc())
        .all()
    )

    alerts = []

    for item in low_stock_records:

        alerts.append({
            "inventory_id": item.inventory_id,
            "product_id": item.product_id,
            "product_name": item.product.product_name,
            "current_stock": item.current_stock,
            "minimum_stock": item.minimum_stock,
            "maximum_stock": item.maximum_stock,
            "shortage_quantity": item.minimum_stock - item.current_stock,
            "alert": "Low stock"
        })

    return jsonify({
        "status": "success",
        "total_alerts": len(alerts),
        "alerts": alerts
    }), 200