from flask import Blueprint, request, jsonify
from datetime import date
from sqlalchemy import select

from database_config import SessionLocal
from app.models.store import StoreModel
from app.models.kpi_value import KPIValueModel

stores_bp = Blueprint("stores", __name__)

@stores_bp.route("/stores/<store_id>/kpis", methods=["GET"])
def get_store_kpis(store_id):

    date_str = request.args.get("date")

    if not date_str:
        return jsonify({"error": "Date parameter is required"}), 400

    try:
        business_date = date.fromisoformat(date_str)
    except ValueError:
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400

    if business_date > date.today():
        return jsonify({"error": "Future dates are not allowed"}), 422

    with SessionLocal() as session:

        store = session.get(StoreModel, store_id)

        if store is None:
            return jsonify({"error": "Store not found"}), 404

        query = select(KPIValueModel).where(
            KPIValueModel.store_id == store_id,
            KPIValueModel.business_date == business_date
        )

        kpi_values = session.execute(query).scalars().all()

        kpis = []

        for item in kpi_values:
            kpis.append({
                "kpi_id": item.kpi_id,
                "version": item.kpi_version,
                "value": float(item.value) if item.value is not None else None,
                "status": item.status,
                "computed_at": item.computed_at.isoformat()
            })

        return jsonify({
            "store_id": store_id,
            "business_date": business_date.isoformat(),
            "kpis": kpis
        }), 200
