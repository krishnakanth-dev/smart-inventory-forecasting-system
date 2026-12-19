from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from decimal import Decimal, InvalidOperation
from io import BytesIO
import math

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

from app import db
from app.models import (
    Product,
    Inventory,
    User,
    Sale,
    Forecast,
    ReorderRecommendation
)
products_bp = Blueprint("products", __name__)


# =====================================
# HELPER: GET AUTHENTICATED USER
# =====================================

def get_current_user():

    user_id = get_jwt_identity()

    return User.query.filter_by(user_id=int(user_id)).first()

# =====================================
# BULK PRODUCT IMPORT HELPERS
# =====================================

IMPORT_MAX_ROWS = 500

IMPORT_COLUMNS = [
    "Product Name",
    "SKU",
    "Category",
    "Unit Price",
    "Supplier Name",
    "Supplier Lead Time",
    "Opening Stock",
    "Estimated Daily Demand",
    "Safety Stock Days"
]


def validate_import_integer(value, field_name, minimum=0):

    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be an integer.")

    try:
        number = Decimal(str(value))

        if not number.is_finite():
            raise ValueError

        if number != number.to_integral_value():
            raise ValueError

        number = int(number)

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid integer.")

    if number < minimum:
        raise ValueError(
            f"{field_name} must be at least {minimum}."
        )

    return number


def calculate_initial_stock_limits(
    daily_demand,
    lead_time,
    safety_stock_days=2
):
    """
    Calculate initial stock limits for a new product.

    These are estimates based on owner-provided daily demand,
    not ML predictions.
    """

    if daily_demand <= 0:
        raise ValueError("Estimated daily demand must be greater than zero.")

    if lead_time <= 0:
        raise ValueError("Supplier lead time must be greater than zero.")

    if safety_stock_days < 0:
        raise ValueError("Safety stock days cannot be negative.")

    safety_stock = math.ceil(
        daily_demand * safety_stock_days
    )

    minimum_stock = math.ceil(
        daily_demand * lead_time + safety_stock
    )

    maximum_stock = math.ceil(
        daily_demand * (lead_time + 7) + safety_stock
    )

    return {
        "safety_stock": safety_stock,
        "minimum_stock": minimum_stock,
        "maximum_stock": maximum_stock
    }


def validate_product_import_rows(rows, business_id):

    validated_rows = []
    errors = []
    seen_skus = set()

    for index, row in enumerate(rows):
        row_number = row.get("_excel_row", index + 2)

        try:

            product_name = row.get("Product Name")
            sku = row.get("SKU")

            if not isinstance(product_name, str) or not product_name.strip():
                raise ValueError("Product Name is required.")

            if not isinstance(sku, str) or not sku.strip():
                raise ValueError("SKU is required.")

            product_name = product_name.strip()
            sku = sku.strip()

            if len(product_name) > 150:
                raise ValueError("Product Name cannot exceed 150 characters.")

            if len(sku) > 100:
                raise ValueError("SKU cannot exceed 100 characters.")

            normalized_sku = sku.casefold()

            if normalized_sku in seen_skus:
                raise ValueError(f"Duplicate SKU '{sku}' in uploaded file.")

            seen_skus.add(normalized_sku)

            existing_product = Product.query.filter(
                Product.business_id == business_id,
                func.lower(Product.sku) == normalized_sku
            ).first()

            if existing_product:
                raise ValueError(f"SKU '{sku}' already exists in your business.")

            # Validate price
            try:
                price = Decimal(str(row.get("Unit Price")))

                if not price.is_finite() or price <= 0:
                    raise InvalidOperation

                if price > Decimal("99999999.99"):
                    raise InvalidOperation

                price = price.quantize(Decimal("0.01"))

            except (InvalidOperation, ValueError, TypeError):
                raise ValueError("Unit Price must be a positive valid amount.")

            # Optional text fields
            category = row.get("Category")
            supplier_name = row.get("Supplier Name")

            if category is not None:
                category = str(category).strip() or None

            if supplier_name is not None:
                supplier_name = str(supplier_name).strip() or None

            if category and len(category) > 100:
                raise ValueError("Category cannot exceed 100 characters.")

            if supplier_name and len(supplier_name) > 150:
                raise ValueError("Supplier Name cannot exceed 150 characters.")

            # Required supplier lead time
            lead_time = validate_import_integer(
                row.get("Supplier Lead Time"),
                "Supplier Lead Time",
                minimum=1
            )

            # Opening stock defaults to zero
            opening_stock = row.get("Opening Stock")

            if opening_stock is None or opening_stock == "":
                opening_stock = 0

            opening_stock = validate_import_integer(
                opening_stock,
                "Opening Stock"
            )

            # Estimated daily demand is required
            daily_demand = Decimal(
                str(row.get("Estimated Daily Demand"))
            )

            if not daily_demand.is_finite() or daily_demand <= 0:
                raise ValueError(
                    "Estimated Daily Demand must be greater than zero."
                )

            # Safety stock days defaults to two
            safety_stock_days = row.get("Safety Stock Days")

            if safety_stock_days is None or safety_stock_days == "":
                safety_stock_days = 2

            safety_stock_days = validate_import_integer(
                safety_stock_days,
                "Safety Stock Days"
            )

            # Calculate initial stock limits
            stock_limits = calculate_initial_stock_limits(
                daily_demand=float(daily_demand),
                lead_time=lead_time,
                safety_stock_days=safety_stock_days
            )

            validated_rows.append({
                "product_name": product_name,
                "sku": sku,
                "category": category,
                "unit_price": str(price),
                "supplier_name": supplier_name,
                "supplier_lead_time": lead_time,
                "current_stock": opening_stock,
                "estimated_daily_demand": float(daily_demand),
                "safety_stock_days": safety_stock_days,
                "safety_stock": stock_limits["safety_stock"],
                "minimum_stock": stock_limits["minimum_stock"],
                "maximum_stock": stock_limits["maximum_stock"]
            })

        except Exception as error:

            errors.append({
                "row": row_number,
                "message": str(error)
            })

    return validated_rows, errors


# =====================================
# 5. DOWNLOAD BULK PRODUCT TEMPLATE
# =====================================

@products_bp.route("/import/template", methods=["GET"])
@jwt_required()
def download_product_import_template():

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Product Import"

    headers = IMPORT_COLUMNS

    worksheet.append(headers)

    # Example row to guide the business owner
    worksheet.append([
        "Rice",
        "RICE001",
        "Grocery",
        60,
        "ABC Suppliers",
        3,
        100,
        10,
        2
    ])

    # Style header
    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="2563EB",
            end_color="2563EB",
            fill_type="solid"
        )
        cell.alignment = Alignment(horizontal="center")

    # Set column widths
    column_widths = {
        "A": 22,
        "B": 18,
        "C": 18,
        "D": 15,
        "E": 22,
        "F": 20,
        "G": 18,
        "H": 25,
        "I": 20
    }

    for column, width in column_widths.items():
        worksheet.column_dimensions[column].width = width

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = "A1:I2"

    file_buffer = BytesIO()
    workbook.save(file_buffer)
    file_buffer.seek(0)

    return send_file(
        file_buffer,
        as_attachment=True,
        download_name="product_import_template.xlsx",
        mimetype=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

# =====================================
# 6. PREVIEW BULK PRODUCT IMPORT
# =====================================

@products_bp.route("/import/preview", methods=["POST"])
@jwt_required()
def preview_product_import():

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    uploaded_file = request.files.get("file")

    if uploaded_file is None:
        return jsonify({
            "status": "error",
            "message": "Please upload an Excel file."
        }), 400

    if not uploaded_file.filename.lower().endswith(".xlsx"):
        return jsonify({
            "status": "error",
            "message": "Only .xlsx files are supported."
        }), 400

    file_content = uploaded_file.read()

    if not file_content:
        return jsonify({
            "status": "error",
            "message": "Uploaded file is empty."
        }), 400

    if len(file_content) > 5 * 1024 * 1024:
        return jsonify({
            "status": "error",
            "message": "File size cannot exceed 5 MB."
        }), 400

    try:

        workbook = load_workbook(
            BytesIO(file_content),
            read_only=True,
            data_only=True
        )

        worksheet = workbook.active

        # Read headers
        header_row = next(
            worksheet.iter_rows(
                min_row=1,
                max_row=1,
                values_only=True
            ),
            None
        )

        if not header_row:
            workbook.close()

            return jsonify({
                "status": "error",
                "message": "Excel file does not contain headers."
            }), 400

        headers = [
            str(value).strip() if value is not None else ""
            for value in header_row
        ]

        if headers != IMPORT_COLUMNS:
            workbook.close()

            return jsonify({
                "status": "error",
                "message": "Excel columns do not match the required template.",
                "required_columns": IMPORT_COLUMNS
            }), 400

        rows = []

        for row_number, values in enumerate(
            worksheet.iter_rows(
                min_row=2,
                values_only=True
            ),
            start=2
        ):

            # Ignore completely empty rows
            if all(value is None for value in values):
                continue

            row_data = dict(zip(IMPORT_COLUMNS, values))

            # Preserve the actual Excel row number
            row_data["_excel_row"] = row_number

            rows.append(row_data)

            if len(rows) > IMPORT_MAX_ROWS:
                workbook.close()

                return jsonify({
                    "status": "error",
                    "message": (
                        f"Maximum {IMPORT_MAX_ROWS} products "
                        "can be imported at once."
                    )
                }), 400

        workbook.close()

        if not rows:
            return jsonify({
                "status": "error",
                "message": "No product records found in the Excel file."
            }), 400

        validated_rows, errors = validate_product_import_rows(
            rows,
            user.business_id
        )

        return jsonify({
            "status": "success",
            "message": "Excel file processed successfully.",
            "total_rows": len(rows),
            "valid_rows": len(validated_rows),
            "invalid_rows": len(errors),
            "preview": validated_rows,
            "errors": errors,
            "can_import": (
                len(validated_rows) == len(rows)
                and len(errors) == 0
            )
        }), 200

    except Exception:

        return jsonify({
            "status": "error",
            "message": "Unable to process Excel file."
        }), 400

# =====================================
# 1. GET ALL PRODUCTS
# =====================================

@products_bp.route("/", methods=["GET"])
@jwt_required()
def get_products():

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    products = Product.query.filter_by(
        business_id=user.business_id
    ).order_by(Product.product_id.desc()).all()

    product_list = []

    for product in products:

        product_list.append({
            "product_id": product.product_id,
            "product_name": product.product_name,
            "category": product.category,
            "sku": product.sku,
            "unit_price": float(product.unit_price),
            "supplier_name": product.supplier_name,
            "supplier_lead_time": product.supplier_lead_time
        })

    return jsonify({
        "status": "success",
        "total_products": len(product_list),
        "products": product_list
    }), 200


# =====================================
# 2. ADD NEW PRODUCT
# =====================================

@products_bp.route("/", methods=["POST"])
@jwt_required()
def add_product():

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

    product_name = data.get("product_name")
    sku = data.get("sku")
    unit_price = data.get("unit_price")

    if not isinstance(product_name, str) or not isinstance(sku, str):
        return jsonify({
            "status": "error",
            "message": "Product name and SKU are required."
        }), 400

    product_name = product_name.strip()
    sku = sku.strip()

    if not product_name or not sku or unit_price is None:
        return jsonify({
            "status": "error",
            "message": "Product name, SKU and unit price are required."
        }), 400

    if len(product_name) > 150 or len(sku) > 100:
        return jsonify({
            "status": "error",
            "message": "Product name or SKU is too long."
        }), 400

    try:
        price = Decimal(str(unit_price))

        if not price.is_finite() or price < 0:
            raise InvalidOperation

    except (InvalidOperation, ValueError, TypeError):
        return jsonify({
            "status": "error",
            "message": "Unit price must be a valid non-negative number."
        }), 400

    category = data.get("category")
    supplier_name = data.get("supplier_name")
    supplier_lead_time = data.get("supplier_lead_time")

    if category is not None and not isinstance(category, str):
        return jsonify({
            "status": "error",
            "message": "Category must be a string."
        }), 400

    if supplier_name is not None and not isinstance(supplier_name, str):
        return jsonify({
            "status": "error",
            "message": "Supplier name must be a string."
        }), 400

    if supplier_lead_time is not None:
        if type(supplier_lead_time) is not int or supplier_lead_time < 0:
            return jsonify({
                "status": "error",
                "message": "Supplier lead time must be a non-negative integer."
            }), 400

    new_product = Product(
        business_id=user.business_id,
        product_name=product_name,
        category=category.strip() if category else None,
        sku=sku,
        unit_price=price,
        supplier_name=supplier_name.strip() if supplier_name else None,
        supplier_lead_time=supplier_lead_time
    )

    try:

        db.session.add(new_product)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Product added successfully!",
            "product": {
                "product_id": new_product.product_id,
                "product_name": new_product.product_name,
                "sku": new_product.sku,
                "unit_price": float(new_product.unit_price),
                "business_id": new_product.business_id
            }
        }), 201

    except IntegrityError:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "A product with this SKU may already exist in your business."
        }), 409

    except Exception:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to add product due to a server error."
        }), 500

# =====================================
# 3. UPDATE PRODUCT
# =====================================

@products_bp.route("/<int:product_id>", methods=["PUT"])
@jwt_required()
def update_product(product_id):

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    # Find product belonging to logged-in business
    product = Product.query.filter_by(
        product_id=product_id,
        business_id=user.business_id
    ).first()

    if product is None:
        return jsonify({
            "status": "error",
            "message": "Product not found."
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "status": "error",
            "message": "A valid JSON object with update fields is required."
        }), 400

    allowed_fields = {
        "product_name",
        "category",
        "sku",
        "unit_price",
        "supplier_name",
        "supplier_lead_time"
    }

    if not set(data.keys()).issubset(allowed_fields):
        return jsonify({
            "status": "error",
            "message": "Request contains unsupported fields."
        }), 400

    # Validate and update product name
    if "product_name" in data:
        value = data["product_name"]

        if not isinstance(value, str) or not value.strip():
            return jsonify({
                "status": "error",
                "message": "Product name must be a non-empty string."
            }), 400

        if len(value.strip()) > 150:
            return jsonify({
                "status": "error",
                "message": "Product name is too long."
            }), 400

        product.product_name = value.strip()

    # Validate and update SKU
    if "sku" in data:
        value = data["sku"]

        if not isinstance(value, str) or not value.strip():
            return jsonify({
                "status": "error",
                "message": "SKU must be a non-empty string."
            }), 400

        if len(value.strip()) > 100:
            return jsonify({
                "status": "error",
                "message": "SKU is too long."
            }), 400

        product.sku = value.strip()

    # Validate and update category
    if "category" in data:
        value = data["category"]

        if value is not None and not isinstance(value, str):
            return jsonify({
                "status": "error",
                "message": "Category must be a string or null."
            }), 400

        product.category = value.strip() if value else None

    # Validate and update supplier
    if "supplier_name" in data:
        value = data["supplier_name"]

        if value is not None and not isinstance(value, str):
            return jsonify({
                "status": "error",
                "message": "Supplier name must be a string or null."
            }), 400

        product.supplier_name = value.strip() if value else None

    # Validate and update unit price
    if "unit_price" in data:
        try:
            price = Decimal(str(data["unit_price"]))

            if not price.is_finite() or price < 0:
                raise InvalidOperation

            product.unit_price = price

        except (InvalidOperation, ValueError, TypeError):
            return jsonify({
                "status": "error",
                "message": "Unit price must be a valid non-negative number."
            }), 400

    # Validate and update supplier lead time
    if "supplier_lead_time" in data:
        value = data["supplier_lead_time"]

        if value is not None:
            if type(value) is not int or value < 0:
                return jsonify({
                    "status": "error",
                    "message": "Supplier lead time must be a non-negative integer or null."
                }), 400

        product.supplier_lead_time = value

    try:
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Product updated successfully!",
            "product": {
                "product_id": product.product_id,
                "product_name": product.product_name,
                "category": product.category,
                "sku": product.sku,
                "unit_price": float(product.unit_price),
                "supplier_name": product.supplier_name,
                "supplier_lead_time": product.supplier_lead_time,
                "business_id": product.business_id
            }
        }), 200

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "This SKU may already exist in your business."
        }), 409

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to update product."
        }), 500

# =====================================
# 4. DELETE PRODUCT
# =====================================

@products_bp.route("/<int:product_id>", methods=["DELETE"])
@jwt_required()
def delete_product(product_id):

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    # Find product belonging to logged-in business
    product = Product.query.filter_by(
        product_id=product_id,
        business_id=user.business_id
    ).first()

    if product is None:
        return jsonify({
            "status": "error",
            "message": "Product not found."
        }), 404

    # Check dependent records
    has_inventory = product.inventory is not None
    has_sales = Sale.query.filter_by(
        product_id=product_id
    ).first() is not None
    has_forecasts = Forecast.query.filter_by(
        product_id=product_id
    ).first() is not None
    has_recommendations = ReorderRecommendation.query.filter_by(
        product_id=product_id
    ).first() is not None

    if (
        has_inventory
        or has_sales
        or has_forecasts
        or has_recommendations
    ):
        return jsonify({
            "status": "error",
            "message": "Cannot delete this product because related inventory or business records exist."
        }), 409

    try:
        db.session.delete(product)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Product deleted successfully!"
        }), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to delete product."
        }), 500


@products_bp.route("/import/confirm", methods=["POST"])
@jwt_required()
def confirm_product_import():

    user = get_current_user()

    if not user or not user.business_id:
        return jsonify({
            "success": False,
            "message": "Business account not found."
        }), 404

    data = request.get_json(silent=True) or {}
    products = data.get("products")

    if not isinstance(products, list) or not products:
        return jsonify({
            "success": False,
            "message": "No products provided for import."
        }), 400

    if len(products) > IMPORT_MAX_ROWS:
        return jsonify({
            "success": False,
            "message": f"You can import a maximum of {IMPORT_MAX_ROWS} products at a time."
        }), 400

    # Convert preview data back into the format
    # expected by the validation function.
    rows = []

    for product in products:

        if not isinstance(product, dict):
            return jsonify({
                "success": False,
                "message": "Invalid product data received."
            }), 400

        rows.append({
            "Product Name": product.get("product_name"),
            "SKU": product.get("sku"),
            "Category": product.get("category"),
            "Unit Price": product.get("unit_price"),
            "Supplier Name": product.get("supplier_name"),
            "Supplier Lead Time": product.get("supplier_lead_time"),
            "Opening Stock": product.get("current_stock"),
            "Estimated Daily Demand": product.get("estimated_daily_demand"),
            "Safety Stock Days": product.get("safety_stock_days")
        })

    # Revalidate all rows on the backend.
    validated_rows, errors = validate_product_import_rows(
        rows,
        user.business_id
    )

    if errors or len(validated_rows) != len(products):

        return jsonify({
            "success": False,
            "message": "Import cancelled. Please correct the invalid product data.",
            "invalid_rows": len(errors),
            "errors": errors
        }), 400

    imported_products = []

    try:

        # Create all products first.
        for row in validated_rows:

            product = Product(
                business_id=user.business_id,
                product_name=row["product_name"],
                sku=row["sku"],
                category=row["category"],
                unit_price=Decimal(row["unit_price"]),
                supplier_name=row["supplier_name"],
                supplier_lead_time=row["supplier_lead_time"]
            )

            db.session.add(product)

            # Flush assigns the product ID without committing.
            db.session.flush()

            # Create the opening inventory record.
            inventory = Inventory(
                product_id=product.product_id,
                current_stock=row["current_stock"],
                minimum_stock=row["minimum_stock"],
                maximum_stock=row["maximum_stock"]
            )

            db.session.add(inventory)

            imported_products.append({
                "product_id": product.product_id,
                "product_name": product.product_name,
                "sku": product.sku,
                "opening_stock": row["current_stock"],
                "minimum_stock": row["minimum_stock"],
                "maximum_stock": row["maximum_stock"]
            })

        # Commit only after every product and inventory record succeeds.
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Products imported successfully.",
            "imported_count": len(imported_products),
            "products": imported_products
        }), 201

    except Exception as e:

        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Product import failed. No products were imported."
        }), 500