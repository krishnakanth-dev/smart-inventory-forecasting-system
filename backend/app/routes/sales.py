from app.services.reorder_service import (
    calculate_maximum_stock_from_verified_history
)
from app.ml.data_loader import load_sales_data
from app.ml.verified_data import prepare_verified_daily_demand

from app.ml.train_model import train_models_for_business

from flask import Blueprint, request, jsonify, send_file
from app.models import (
    Sale,
    Product,
    User,
    Inventory,
    SalesImportBatch,
    SalesDataCompleteness
)
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
from sqlalchemy import func

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

from io import BytesIO
import hashlib
import json
import math

from app import db

sales_bp = Blueprint("sales", __name__)

def get_current_user():
    user_id = get_jwt_identity()
    return User.query.filter_by(user_id=int(user_id)).first()


# =========================================
# INVALIDATE SALES COMPLETENESS
# =========================================

def mark_sales_dates_incomplete(business_id, sales_dates):

    if not sales_dates:
        return

    records = SalesDataCompleteness.query.filter(
        SalesDataCompleteness.business_id == business_id,
        SalesDataCompleteness.sales_date.in_(sales_dates)
    ).all()

    for record in records:
        record.is_complete = False

# =========================================
# SALES DATA COMPLETENESS
# =========================================

# POST /api/sales/completeness
# Confirm whether all sales for a date are recorded.

@sales_bp.route("/completeness", methods=["POST"])
@jwt_required()
def update_sales_completeness():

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
            "message": "Invalid request data."
        }), 400

    sales_date_value = data.get("sales_date")
    is_complete = data.get("is_complete")

    # Validate date
    try:
        if not isinstance(sales_date_value, str):
            raise ValueError()

        sales_date = date.fromisoformat(sales_date_value)

    except ValueError:
        return jsonify({
            "status": "error",
            "message": "sales_date must use YYYY-MM-DD format."
        }), 400

    # Future dates cannot be confirmed
    if sales_date > date.today():
        return jsonify({
            "status": "error",
            "message": "Future dates cannot be marked complete."
        }), 400

    # Validate completion status
    if type(is_complete) is not bool:
        return jsonify({
            "status": "error",
            "message": "is_complete must be true or false."
        }), 400

    try:

        record = SalesDataCompleteness.query.filter_by(
            business_id=user.business_id,
            sales_date=sales_date
        ).first()

        if record:
            record.is_complete = is_complete

        else:
            record = SalesDataCompleteness(
                business_id=user.business_id,
                sales_date=sales_date,
                is_complete=is_complete
            )

            db.session.add(record)

        db.session.commit()

        return jsonify({
            "status": "success",
            "message": (
                "Sales data marked complete."
                if is_complete
                else "Sales data marked incomplete."
            ),
            "sales_date": sales_date.isoformat(),
            "is_complete": record.is_complete
        }), 200

    except Exception:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Unable to update sales data completeness."
        }), 500


# GET /api/sales/completeness
# Retrieve completeness records for the authenticated business.

@sales_bp.route("/completeness", methods=["GET"])
@jwt_required()
def get_sales_completeness():

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found."
        }), 404

    records = (
        SalesDataCompleteness.query
        .filter_by(business_id=user.business_id)
        .order_by(SalesDataCompleteness.sales_date.desc())
        .all()
    )

    return jsonify({
    "status": "success",
    "total_records": len(records),
    "records": [
        {
            "sales_date": record.sales_date.isoformat(),
            "is_complete": record.is_complete,
            "updated_at": (
                record.updated_at.isoformat()
                if record.updated_at else None
            )
        }
        for record in records
    ]
}), 200

# =========================================
# HISTORICAL SALES IMPORT SETTINGS
# =========================================

SALES_IMPORT_MAX_ROWS = 500
SALES_IMPORT_MAX_FILE_SIZE = 5 * 1024 * 1024

SALES_IMPORT_COLUMNS = [
    "Product SKU",
    "Quantity Sold",
    "Unit Price",
    "Sale Date"
]

# =========================================
# API 5: DOWNLOAD HISTORICAL SALES TEMPLATE
# GET /api/sales/import/template
# =========================================

@sales_bp.route("/import/template", methods=["GET"])
@jwt_required()
def download_sales_import_template():

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Historical Sales"

    # Add column headings
    worksheet.append(SALES_IMPORT_COLUMNS)

    # Add example records
    worksheet.append([
        "TEST-001",
        5,
        60.00,
        date.today().isoformat()
    ])

    worksheet.append([
        "TEST-002",
        3,
        45.00,
        date.today().isoformat()
    ])

    # Style headings
    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    for cell in worksheet[1]:
        cell.font = Font(
            bold=True,
            color="FFFFFF"
        )
        cell.fill = header_fill
        cell.alignment = Alignment(
            horizontal="center"
        )

    # Set column widths
    worksheet.column_dimensions["A"].width = 20
    worksheet.column_dimensions["B"].width = 18
    worksheet.column_dimensions["C"].width = 15
    worksheet.column_dimensions["D"].width = 18

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = "A1:D3"

    # Add instructions
    instructions = workbook.create_sheet("Instructions")

    instructions.append(["Historical Sales Import Instructions"])
    instructions.append(["Enter your actual historical sales records in the Historical Sales sheet."])
    instructions.append(["Product SKU must match an existing product in your business."])
    instructions.append(["Quantity Sold must be a positive whole number."])
    instructions.append(["Unit Price must be a valid amount with up to 2 decimal places."])
    instructions.append(["Sale Date must use YYYY-MM-DD format."])
    instructions.append(["Delete the example records before importing your actual data."])
    instructions.append(["Maximum 500 sales records per upload."])

    instructions.column_dimensions["A"].width = 100
    instructions["A1"].font = Font(bold=True, size=14)

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="historical_sales_template.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# =========================================
# HISTORICAL SALES VALIDATION HELPERS
# =========================================

def validate_sales_import_integer(value, field_name):

    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be a positive integer.")

    try:
        number = Decimal(str(value))

        if not number.is_finite():
            raise ValueError()

        if number != number.to_integral_value():
            raise ValueError()

        number = int(number)

        if number <= 0:
            raise ValueError()

        return number

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(
            f"{field_name} must be a positive integer."
        )


def validate_sales_import_price(value):

    if isinstance(value, bool):
        raise ValueError(
            "Unit Price must be a valid non-negative amount."
        )

    try:
        price = Decimal(str(value))

        if not price.is_finite() or price < 0:
            raise ValueError()

        if price.as_tuple().exponent < -2:
            raise ValueError()

        if price > Decimal("99999999.99"):
            raise ValueError()

        return price

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(
            "Unit Price must be a valid non-negative amount "
            "with at most 2 decimal places."
        )


def validate_sales_import_date(value):

    try:
        if isinstance(value, datetime):
            sale_date = value.date()

        elif isinstance(value, date):
            sale_date = value

        elif isinstance(value, str):
            sale_date = date.fromisoformat(value.strip())

        else:
            raise ValueError()

    except (ValueError, TypeError):
        raise ValueError(
            "Sale Date must be a valid date in YYYY-MM-DD format."
        )

    # Future sales dates are not allowed.
    if sale_date > date.today():
        raise ValueError(
            "Sale Date cannot be in the future."
        )

    return sale_date


def calculate_sales_import_hash(sales_rows):

    # Sort rows so rearranging the same dataset
    # does not bypass duplicate-import protection.
    normalized_rows = sorted(
        sales_rows,
        key=lambda row: (
            row["product_id"],
            row["quantity_sold"],
            row["unit_price"],
            row["sale_date"]
        )
    )

    canonical_data = json.dumps(
        normalized_rows,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        canonical_data.encode("utf-8")
    ).hexdigest()

# =========================================
# API 6: PREVIEW HISTORICAL SALES IMPORT
# POST /api/sales/import/preview
# =========================================

@sales_bp.route("/import/preview", methods=["POST"])
@jwt_required()
def preview_sales_import():

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 404

    uploaded_file = request.files.get("file")

    if not uploaded_file:
        return jsonify({
            "status": "error",
            "message": "Please upload an Excel file."
        }), 400

    if not uploaded_file.filename.lower().endswith(".xlsx"):
        return jsonify({
            "status": "error",
            "message": "Only .xlsx files are supported."
        }), 400

    if request.content_length and (
        request.content_length > SALES_IMPORT_MAX_FILE_SIZE
    ):
        return jsonify({
            "status": "error",
            "message": "File size must not exceed 5 MB."
        }), 400

    try:
        file_content = uploaded_file.read()

        if len(file_content) > SALES_IMPORT_MAX_FILE_SIZE:
            return jsonify({
                "status": "error",
                "message": "File size must not exceed 5 MB."
            }), 400

        workbook = load_workbook(
            BytesIO(file_content),
            read_only=True,
            data_only=True
        )

        worksheet = workbook["Historical Sales"] if (
            "Historical Sales" in workbook.sheetnames
        ) else workbook.active

        headers = [
            cell.value
            for cell in next(
                worksheet.iter_rows(
                    min_row=1,
                    max_row=1
                ),
                []
            )
        ]

        if headers != SALES_IMPORT_COLUMNS:
            workbook.close()

            return jsonify({
                "status": "error",
                "message": "Excel columns do not match the required template.",
                "required_columns": SALES_IMPORT_COLUMNS
            }), 400

        # Retrieve only this business's products
        products = Product.query.filter_by(
            business_id=user.business_id
        ).all()

        product_map = {
            product.sku.strip().lower(): product
            for product in products
            if product.sku
        }

        preview_rows = []
        errors = []

        for row_number, row in enumerate(
            worksheet.iter_rows(min_row=2, values_only=True),
            start=2
        ):

            if not any(value is not None for value in row):
                continue

            if len(preview_rows) + len(errors) >= SALES_IMPORT_MAX_ROWS:
                errors.append({
                    "row": row_number,
                    "error": "Maximum 500 sales records are allowed."
                })
                break

            try:
                sku = row[0]

                if not isinstance(sku, str) or not sku.strip():
                    raise ValueError("Product SKU is required.")

                sku = sku.strip()

                product = product_map.get(sku.lower())

                if product is None:
                    raise ValueError(
                        f"SKU '{sku}' does not exist in your business."
                    )

                quantity = validate_sales_import_integer(
                    row[1],
                    "Quantity Sold"
                )

                price = validate_sales_import_price(row[2])

                sale_date = validate_sales_import_date(row[3])

                preview_rows.append({
                    "product_id": product.product_id,
                    "product_sku": product.sku,
                    "product_name": product.product_name,
                    "quantity_sold": quantity,
                    "unit_price": str(price),
                    "sale_date": sale_date.isoformat()
                })

            except (ValueError, IndexError) as error:
                errors.append({
                    "row": row_number,
                    "error": str(error)
                })

        workbook.close()

        # Calculate dataset fingerprint only if all rows are valid
        file_hash = None

        if preview_rows and not errors:
            file_hash = calculate_sales_import_hash(
                preview_rows
            )

        can_import = (
            len(preview_rows) > 0
            and len(errors) == 0
        )

        return jsonify({
            "status": "success",
            "message": (
                "All sales records passed validation."
                if can_import
                else "Please correct the errors before importing."
            ),
            "total_rows": len(preview_rows) + len(errors),
            "valid_rows": len(preview_rows),
            "invalid_rows": len(errors),
            "can_import": can_import,
            "file_hash": file_hash,
            "preview": preview_rows,
            "errors": errors
        }), 200

    except Exception:
        return jsonify({
            "status": "error",
            "message": "Unable to read the Excel file. Please check its format."
        }), 400


# =========================================
# API 7: CONFIRM HISTORICAL SALES IMPORT
# POST /api/sales/import/confirm
# =========================================

@sales_bp.route("/import/confirm", methods=["POST"])
@jwt_required()
def confirm_sales_import():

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
            "message": "Invalid request data."
        }), 400

    submitted_rows = data.get("sales")

    if not isinstance(submitted_rows, list) or not submitted_rows:
        return jsonify({
            "status": "error",
            "message": "No sales records were provided."
        }), 400

    if len(submitted_rows) > SALES_IMPORT_MAX_ROWS:
        return jsonify({
            "status": "error",
            "message": "Maximum 500 sales records are allowed."
        }), 400

    validated_rows = []

    try:

        # Revalidate every submitted record on the server.
        for index, row in enumerate(submitted_rows, start=1):

            if not isinstance(row, dict):
                raise ValueError(
                    f"Invalid data in record {index}."
                )

            sku = row.get("product_sku")

            if not isinstance(sku, str) or not sku.strip():
                raise ValueError(
                    f"Product SKU is missing in record {index}."
                )

            sku = sku.strip()

            product = Product.query.filter(
                Product.business_id == user.business_id,
                func.lower(Product.sku) == sku.lower()
            ).first()

            if product is None:
                raise ValueError(
                    f"SKU '{sku}' does not exist in your business."
                )

            # Ensure the submitted product ID matches the SKU.
            if row.get("product_id") != product.product_id:
                raise ValueError(
                    f"Product information mismatch in record {index}."
                )

            quantity = validate_sales_import_integer(
                row.get("quantity_sold"),
                "Quantity Sold"
            )

            price = validate_sales_import_price(
                row.get("unit_price")
            )

            sale_date = validate_sales_import_date(
                row.get("sale_date")
            )

            # Rebuild trusted data using database product details.
            validated_rows.append({
                "product_id": product.product_id,
                "product_sku": product.sku,
                "product_name": product.product_name,
                "quantity_sold": quantity,
                "unit_price": str(price),
                "sale_date": sale_date.isoformat()
            })

        # Calculate the same fingerprint used during preview.
        file_hash = calculate_sales_import_hash(
            validated_rows
        )

        # Prevent importing the same dataset twice.
        existing_batch = SalesImportBatch.query.filter_by(
            business_id=user.business_id,
            file_hash=file_hash
        ).first()

        if existing_batch:
            return jsonify({
                "status": "error",
                "message": (
                    "This historical sales dataset has "
                    "already been imported."
                )
            }), 409

        # Prepare historical sales records.
        sales_to_insert = []

        for row in validated_rows:

            sales_to_insert.append(
                Sale(
                    product_id=row["product_id"],
                    quantity_sold=row["quantity_sold"],
                    unit_price=Decimal(row["unit_price"]),
                    sale_date=date.fromisoformat(
                        row["sale_date"]
                    )
                )
            )

        # Create the import batch record.
        import_batch = SalesImportBatch(
            business_id=user.business_id,
            file_hash=file_hash,
            imported_rows=len(sales_to_insert)
        )

        # Insert sales and batch in the same transaction.
        db.session.add_all(sales_to_insert)
        db.session.add(import_batch)

        # Invalidate completeness for dates receiving new sales.
        imported_dates = {
            date.fromisoformat(row["sale_date"])
            for row in validated_rows
        }

        mark_sales_dates_incomplete(
            user.business_id,
            imported_dates
        )


        db.session.commit()

        # -----------------------------------------
        # Automatically train ML models after import
        # -----------------------------------------

        training_result = {
            "status": "failed",
            "message": "Sales were imported, but automatic model training failed.",
            "trained_products": [],
            "trained_count": 0
        }

        try:
            trained_models = train_models_for_business(
                user.business_id
            )

            training_result = {
                "status": "success",
                "message": "ML models trained successfully.",
                "trained_products": [
                    {
                        "product_id": item["product_id"],
                        "product_name": item["product_name"],
                        "model_name": item["model_name"],
                        "training_records": item["training_records"]
                    }
                    for item in trained_models
                ],
                "trained_count": len(trained_models)
            }

        except ValueError as error:
            training_result["status"] = "not_ready"
            training_result["message"] = str(error)

        except Exception:
            training_result["status"] = "failed"

        return jsonify({
            "status": "success",
            "message": "Historical sales imported successfully!",
            "imported_rows": len(sales_to_insert),
            "inventory_updated": False,
            "training": training_result
        }), 201

    except ValueError as error:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except IntegrityError:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": (
                "This dataset may already have been imported. "
                "Please refresh and check your sales history."
            )
        }), 409

    except Exception:

        db.session.rollback()

        return jsonify({
            "status": "error",
            "message": "Failed to import historical sales."
        }), 500

# --------------------------------------------------
# API 1: Record a New Sale
# POST /api/sales/
# --------------------------------------------------

@sales_bp.route("/", methods=["POST"])
@jwt_required()
def add_sale():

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

    product_id = data.get("product_id")
    quantity_sold = data.get("quantity_sold")
    unit_price = data.get("unit_price")
    sale_date = data.get("sale_date")

    # Validate required fields
    if product_id is None or quantity_sold is None or unit_price is None:
        return jsonify({
            "status": "error",
            "message": "product_id, quantity_sold and unit_price are required"
        }), 400

    # Validate product ID
    if type(product_id) is not int or product_id <= 0:
        return jsonify({
            "status": "error",
            "message": "product_id must be a positive integer"
        }), 400

    # Validate quantity
    if type(quantity_sold) is not int or quantity_sold <= 0:
        return jsonify({
            "status": "error",
            "message": "quantity_sold must be a positive integer"
        }), 400

    # Validate unit price
    if isinstance(unit_price, bool):
        return jsonify({
            "status": "error",
            "message": "unit_price must be a valid non-negative number"
        }), 400

    try:
        unit_price = Decimal(str(unit_price))

        if not unit_price.is_finite() or unit_price < 0:
            raise ValueError()

        if unit_price.as_tuple().exponent < -2:
            raise ValueError()

        if unit_price > Decimal("99999999.99"):
            raise ValueError()

    except (InvalidOperation, ValueError):
        return jsonify({
            "status": "error",
            "message": "unit_price must be a valid non-negative amount with at most 2 decimal places"
        }), 400

    # Validate sale date
    if sale_date is None:
        sale_date = date.today()

    else:
        try:
            if not isinstance(sale_date, str):
                raise ValueError()

            sale_date = date.fromisoformat(sale_date)

        except ValueError:
            return jsonify({
                "status": "error",
                "message": "sale_date must be in YYYY-MM-DD format"
            }), 400

    # Reject future sale dates.
    if sale_date > date.today():
        return jsonify({
            "status": "error",
            "message": "Sale date cannot be in the future."
        }), 400
    # Verify that product belongs to authenticated user's business
    product = Product.query.filter_by(
        product_id=product_id,
        business_id=user.business_id
    ).first()

    if product is None:
        return jsonify({
            "status": "error",
            "message": "Product not found in your business"
        }), 404

    # Lock the inventory row to prevent concurrent overselling
    inventory = (
        Inventory.query
    .filter_by(product_id=product_id)
    .with_for_update()
    .first()
    )

    if not inventory:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Inventory record not found for this product"
        }), 409

    # Check available stock
    if inventory.current_stock < quantity_sold:
        db.session.rollback()
        return jsonify({
            "status": "error",
            "message": "Insufficient stock",
            "current_stock": inventory.current_stock,
            "requested_quantity": quantity_sold
        }), 409

    # Create sale record
    new_sale = Sale(
        product_id=product_id,
        quantity_sold=quantity_sold,
        unit_price=unit_price,
        sale_date=sale_date
    )
    # Reduce inventory stock
    inventory.current_stock -= quantity_sold
    try:
        # 1. Save sale and inventory deduction
        db.session.add(new_sale)

        # Invalidate completeness if this date was previously confirmed.
        mark_sales_dates_incomplete(
            user.business_id,
            {sale_date}
        )

        db.session.commit()

        # 2. Preserve committed sale details.
        # The sale transaction has already succeeded.
        committed_sale_id = new_sale.sale_id
        committed_product_id = new_sale.product_id
        committed_quantity = new_sale.quantity_sold
        committed_unit_price = new_sale.unit_price
        committed_sale_date = new_sale.sale_date
        committed_product_name = product.product_name

        # Calculate a fallback for the MySQL-generated total.
        committed_total_amount = (
            committed_unit_price * committed_quantity
        )

        # Try retrieving the database-generated total.
        # A refresh failure must not make a committed sale
        # appear unsuccessful.
        try:
            db.session.refresh(new_sale)

            if new_sale.total_amount is not None:
                committed_total_amount = new_sale.total_amount

        except Exception:
            db.session.rollback()


        # 3. Recalculate maximum stock using verified sales history
        maximum_stock_updated = False

        try:
            sales_data = load_sales_data(user.business_id)

            if not sales_data.empty:

                daily_data = prepare_verified_daily_demand(
                    business_id=user.business_id,
                    sales_data=sales_data,
                    product_id=product_id
                )

                product_history = daily_data[
                    daily_data["product_id"] == product_id
                ]

                if len(product_history) >= 2:

                    maximum_stock_data = (
                        calculate_maximum_stock_from_verified_history(
                            product_history=product_history,
                            lead_time=product.supplier_lead_time,
                            service_level_z=1.65,
                            review_period=7
                        )
                    )

                    # Update maximum stock
                    inventory.maximum_stock = (
                        maximum_stock_data["maximum_stock"]
                    )

                    db.session.commit()

                    maximum_stock_updated = True

        except Exception:
            # Keep the successfully recorded sale.
            # Roll back only the maximum-stock update.
            db.session.rollback()

        return jsonify({
        "status": "success",
        "message": "Sale recorded successfully!",
        "maximum_stock_updated": maximum_stock_updated,
        "sale": {
            "sale_id": committed_sale_id,
            "product_id": committed_product_id,
            "product_name": committed_product_name,
            "quantity_sold": committed_quantity,
            "unit_price": str(committed_unit_price),
            "total_amount": str(committed_total_amount),
            "sale_date": committed_sale_date.isoformat()
        }
    }), 201

    except IntegrityError:
        db.session.rollback()

        return jsonify({
        "status": "error",
        "message": "Database constraint violation"
    }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
        "status": "error",
        "message": "Failed to record sale"
    }), 500
# --------------------------------------------------
# API 2: Get Sales History
# GET /api/sales/
# --------------------------------------------------

@sales_bp.route("/", methods=["GET"])
@jwt_required()
def get_sales():

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 404

    sales_records = (
        Sale.query
        .join(Product)
        .filter(Product.business_id == user.business_id)
        .order_by(
            Sale.sale_date.desc(),
            Sale.sale_id.desc()
        )
        .all()
    )

    sales_list = []

    for sale in sales_records:

        sales_list.append({
            "sale_id": sale.sale_id,
            "product_id": sale.product_id,
            "product_name": sale.product.product_name,
            "quantity_sold": sale.quantity_sold,
            "unit_price": str(sale.unit_price),
            "total_amount": str(sale.total_amount),
            "sale_date": sale.sale_date.isoformat()
        })

    return jsonify({
        "status": "success",
        "total_records": len(sales_list),
        "sales": sales_list
    }), 200

# --------------------------------------------------
# API 3: Get Sale by ID
# GET /api/sales/<sale_id>
# --------------------------------------------------

@sales_bp.route("/<int:sale_id>", methods=["GET"])
@jwt_required()
def get_sale_by_id(sale_id):

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 404

    sale = (
        Sale.query
        .join(Product)
        .filter(
            Sale.sale_id == sale_id,
            Product.business_id == user.business_id
        )
        .first()
    )

    if sale is None:
        return jsonify({
            "status": "error",
            "message": "Sale not found"
        }), 404

    return jsonify({
        "status": "success",
        "sale": {
            "sale_id": sale.sale_id,
            "product_id": sale.product_id,
            "product_name": sale.product.product_name,
            "quantity_sold": sale.quantity_sold,
            "unit_price": str(sale.unit_price),
            "total_amount": str(sale.total_amount),
            "sale_date": sale.sale_date.isoformat()
        }
    }), 200

# --------------------------------------------------
# API 4: Sales Summary
# GET /api/sales/summary
# --------------------------------------------------

@sales_bp.route("/summary", methods=["GET"])
@jwt_required()
def get_sales_summary():

    user = get_current_user()

    if user is None:
        return jsonify({
            "status": "error",
            "message": "User not found"
        }), 404

    # Filter sales belonging to the authenticated business
    business_sales = (
        db.session.query(Sale)
        .join(Product)
        .filter(Product.business_id == user.business_id)
    )

    # Calculate summary statistics
    summary = business_sales.with_entities(
        func.count(Sale.sale_id).label("total_transactions"),
        func.coalesce(func.sum(Sale.quantity_sold), 0).label("total_units_sold"),
        func.coalesce(func.sum(Sale.total_amount), 0).label("total_revenue"),
        func.coalesce(func.avg(Sale.total_amount), 0).label("average_sale_value")
    ).first()

    # Find best-selling product by total quantity sold
    best_selling = (
        db.session.query(
            Product.product_id,
            Product.product_name,
            func.sum(Sale.quantity_sold).label("total_quantity")
        )
        .join(Sale, Sale.product_id == Product.product_id)
        .filter(Product.business_id == user.business_id)
        .group_by(Product.product_id, Product.product_name)
        .order_by(func.sum(Sale.quantity_sold).desc(), Product.product_id.asc())
        .first()
    )

    # Revenue by product
    revenue_records = (
        db.session.query(
            Product.product_id,
            Product.product_name,
            func.sum(Sale.total_amount).label("total_revenue")
        )
        .join(Sale, Sale.product_id == Product.product_id)
        .filter(Product.business_id == user.business_id)
        .group_by(Product.product_id, Product.product_name)
        .order_by(func.sum(Sale.total_amount).desc())
        .all()
    )

    revenue_by_product = [
        {
            "product_id": item.product_id,
            "product_name": item.product_name,
            "total_revenue": str(item.total_revenue)
        }
        for item in revenue_records
    ]

    best_selling_product = None

    if best_selling:
        best_selling_product = {
            "product_id": best_selling.product_id,
            "product_name": best_selling.product_name,
            "total_quantity_sold": int(best_selling.total_quantity)
        }

    return jsonify({
        "status": "success",
        "summary": {
            "total_transactions": int(summary.total_transactions),
            "total_units_sold": int(summary.total_units_sold),
            "total_revenue": str(summary.total_revenue),
            "average_sale_value": str(summary.average_sale_value),
            "best_selling_product": best_selling_product,
            "revenue_by_product": revenue_by_product
        }
    }), 200