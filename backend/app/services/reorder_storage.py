from app import db
from app.models import ReorderRecommendation


def save_reorder_recommendation(recommendation):

    product_id = recommendation["product_id"]
    recommended_quantity = recommendation["recommended_quantity"]

    # No purchase is necessary when recommended quantity is zero
    if recommended_quantity <= 0:
        db.session.commit()
        return {
            "saved": False,
            "message": "No reorder required.",
            "recommended_quantity": 0
        }

    try:
        # Find an existing pending recommendation
        existing = ReorderRecommendation.query.filter_by(
            product_id=product_id,
            recommendation_status="pending"
        ).first()

        if existing:
            # Update the existing pending recommendation
            existing.current_stock = recommendation["current_stock"]
            existing.predicted_demand = recommendation["predicted_demand"]
            existing.recommended_quantity = recommended_quantity

            saved_record = existing

        else:
            # Create a new recommendation
            saved_record = ReorderRecommendation(
                product_id=product_id,
                current_stock=recommendation["current_stock"],
                predicted_demand=recommendation["predicted_demand"],
                recommended_quantity=recommended_quantity,
                recommendation_status="pending"
            )

            db.session.add(saved_record)

        db.session.commit()

        return {
            "saved": True,
            "message": "Reorder recommendation saved successfully.",
            "recommendation_id": saved_record.recommendation_id,
            "product_id": product_id,
            "current_stock": saved_record.current_stock,
            "predicted_demand": float(saved_record.predicted_demand),
            "recommended_quantity": saved_record.recommended_quantity,
            "recommendation_status": saved_record.recommendation_status
        }

    except Exception:
        db.session.rollback()
        raise