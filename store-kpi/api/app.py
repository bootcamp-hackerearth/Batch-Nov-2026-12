from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Flask, request, jsonify

from database.connection import create_database_session
from database.store_models import StoreModel
from database.kpi_value_model import KPIValueModel
from database.kpi_definition_model import KPIDefinitionModel

app = Flask(__name__)

engine = None
SessionLocal = None


@app.route("/")
def home():
    return {"message": "Store KPI API is running"}


@app.route("/api/v1/stores/<store_id>/kpis", methods=["GET"])
def get_store_kpis(store_id):

    date_string = request.args.get("date")

    if not date_string:
        return jsonify({"error": "Date parameter is required"}), 400

    try:
        business_date = datetime.strptime(
            date_string, "%Y-%m-%d"
        ).date()
    except ValueError:
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400

    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()

    if business_date > today:
        return jsonify({"error": "Future dates are not allowed"}), 422

    session = SessionLocal()

    try:
        store = session.query(StoreModel).filter_by(
            store_id=store_id
        ).first()

        if store is None:
            return jsonify({"error": "Store not found"}), 404

        results = (
            session.query(KPIValueModel, KPIDefinitionModel)
            .join(
                KPIDefinitionModel,
                (KPIValueModel.kpi_id == KPIDefinitionModel.kpi_id)
                & (KPIValueModel.kpi_version == KPIDefinitionModel.version)
            )
            .filter(
                KPIValueModel.store_id == store_id,
                KPIValueModel.business_date == business_date
            )
            .all()
        )

        response = []

        for kpi_value, kpi_definition in results:
            response.append({
                "kpi_id": kpi_value.kpi_id,
                "value": (
                    float(kpi_value.value)
                    if kpi_value.value is not None else None
                ),
                "unit": kpi_definition.unit,
                "status": kpi_value.status,
                "version": kpi_value.kpi_version
            })

        return jsonify(response), 200

    finally:
        session.close()


@app.route("/api/v1/stores/<store_id>/trend", methods=["GET"])
def get_store_trend(store_id):

    kpi_id = request.args.get("kpi")
    days_string = request.args.get("days", "7")

    if not kpi_id:
        return jsonify({"error": "KPI parameter is required"}), 400

    try:
        days = int(days_string)

        if days <= 0:
            return jsonify({"error": "Days must be a positive integer"}), 400

    except ValueError:
        return jsonify({"error": "Days must be a positive integer"}), 400

    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    start_date = today - timedelta(days=days - 1)

    session = SessionLocal()

    try:
        kpi_definition = session.query(KPIDefinitionModel).filter_by(
            kpi_id=kpi_id
        ).first()

        if kpi_definition is None:
            return jsonify({"error": "Unknown KPI"}), 404

        results = (
            session.query(KPIValueModel)
            .filter(
                KPIValueModel.store_id == store_id,
                KPIValueModel.kpi_id == kpi_id,
                KPIValueModel.business_date >= start_date,
                KPIValueModel.business_date <= today
            )
            .order_by(KPIValueModel.business_date.asc())
            .all()
        )

        response = []

        for record in results:
            response.append({
                "date": record.business_date.isoformat(),
                "value": (
                    float(record.value)
                    if record.value is not None else None
                ),
                "status": record.status
            })

        return jsonify(response), 200

    finally:
        session.close()


@app.route("/api/v1/regions/<region>/ranking", methods=["GET"])
def get_regional_ranking(region):

    requested_kpi = request.args.get("kpi", "in_stock_rate")

    kpi_mapping = {
        "in_stock_rate": "STOCK"
    }

    kpi_id = kpi_mapping.get(requested_kpi, requested_kpi)

    session = SessionLocal()

    try:
        stores = session.query(StoreModel).filter_by(
            region=region
        ).all()

        if not stores:
            return jsonify({"error": "Unknown region"}), 404

        kpi_definition = session.query(KPIDefinitionModel).filter_by(
            kpi_id=kpi_id
        ).first()

        if kpi_definition is None:
            return jsonify({"error": "Unknown KPI"}), 404

        store_ids = [store.store_id for store in stores]

        latest_date = (
            session.query(KPIValueModel.business_date)
            .filter(KPIValueModel.kpi_id == kpi_id)
            .order_by(KPIValueModel.business_date.desc())
            .first()
        )

        if latest_date is None:
            return jsonify([]), 200

        latest_date = latest_date[0]

        results = (
            session.query(KPIValueModel)
            .filter(
                KPIValueModel.store_id.in_(store_ids),
                KPIValueModel.kpi_id == kpi_id,
                KPIValueModel.business_date == latest_date,
                KPIValueModel.value.isnot(None)
            )
            .order_by(KPIValueModel.value.desc())
            .all()
        )

        response = []
        previous_value = None
        current_rank = 0

        for index, record in enumerate(results, start=1):

            if record.value != previous_value:
                current_rank = index

            response.append({
                "store_id": record.store_id,
                "value": float(record.value),
                "rank": current_rank
            })

            previous_value = record.value

        return jsonify(response), 200

    finally:
        session.close()


if __name__ == "__main__":
    engine, SessionLocal = create_database_session()
    print("Database connection configured successfully.")

    app.run(debug=False)