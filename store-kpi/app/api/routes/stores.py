from flask import Blueprint, request, jsonify
from datetime import date
from sqlalchemy import select
from datetime import date, timedelta

from database_config import SessionLocal
from app.models.store import StoreModel
from app.models.kpi_value import KPIValueModel
from app.models.kpi_definition import KPIDefinitionModel

from comparison.fair import calculate_fair_comparison
from comparison.exceptions import InsufficientStoresError

stores_bp = Blueprint("stores", __name__)

@stores_bp.route("/<store_id>/kpis", methods=["GET"])
def get_store_kpis(store_id):
    '''
    Fetch the computed KPI values for the given store and business date.
    '''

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

@stores_bp.route("/<store_id>/trend", methods=["GET"])
def get_store_trend(store_id):
    '''
    Returns the KPI trend for the given store and KPI for the specified 
    no. of days.
    '''

    kpi_id = request.args.get("kpi")
    days_str = request.args.get("days", "7")

    if not kpi_id:
        return jsonify({"error": "KPI parameter is required"}), 400

    try:
        days = int(days_str)
    except ValueError:
        return jsonify({"error": "Days must be an integer"}), 400

    if days <= 0:
        return jsonify({"error": "Days must be greater than zero"}), 400

    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)

    with SessionLocal() as session:

        store = session.get(StoreModel, store_id)

        if store is None:
            return jsonify({"error": "Store not found"}), 404

        kpi_query = select(KPIDefinitionModel).where(
            KPIDefinitionModel.kpi_id == kpi_id
        )

        kpi = session.execute(kpi_query).first()

        if kpi is None:
            return jsonify({"error": "Unknown KPI"}), 404

        query = select(KPIValueModel).where(
            KPIValueModel.store_id == store_id,
            KPIValueModel.kpi_id == kpi_id,
            KPIValueModel.business_date >= start_date,
            KPIValueModel.business_date <= end_date
        ).order_by(KPIValueModel.business_date)

        records = session.execute(query).scalars().all()

        trend = []

        for item in records:
            trend.append({
                "date": item.business_date.isoformat(),
                "value": float(item.value) if item.value is not None else None,
                "status": item.status
            })

        return jsonify(trend), 200



@stores_bp.route("/<store_id>/comparison", methods=["GET"])
def get_store_comparison(store_id):

    date_str = request.args.get("date")

    if not date_str:
        return jsonify({"error": "Date is required"}), 400

    try:
        business_date = date.fromisoformat(date_str)
    except ValueError:
        return jsonify({"error": "Invalid date format"}), 400

    with SessionLocal() as session:

        # Get requested store
        query = select(StoreModel).where(
            StoreModel.store_id == store_id
        )
        store = session.execute(query).scalars().first()

        if store is None:
            return jsonify({"error": "Store not found"}), 404

        # Get stores belonging to the same format
        query = select(StoreModel).where(
            StoreModel.format == store.format
        )
        stores = session.execute(query).scalars().all()

        store_ids = [s.store_id for s in stores]

        query = select(KPIValueModel).where(
            KPIValueModel.store_id.in_(store_ids),
            KPIValueModel.business_date == business_date
        )
        kpi_values = session.execute(query).scalars().all()

        # Get unique KPI IDs
        kpi_ids = set(kpi.kpi_id for kpi in kpi_values)

        results = []

        try:
            for kpi_id in kpi_ids:

                query = select(KPIDefinitionModel).where(
                    KPIDefinitionModel.kpi_id == kpi_id
                )

                definition = session.execute(query).scalars().first()

                name = definition.name if definition else kpi_id

                index = calculate_fair_comparison(
                    stores,
                    kpi_values,
                    store_id,
                    kpi_id,
                    business_date
                )

                if index is not None:
                    results.append({
                        "kpi_id": kpi_id,
                        "kpi_name": name,
                        "index": float(index)
                    })

        except InsufficientStoresError as e:
            return jsonify({"error": str(e)}), 404
        return jsonify(results), 200
