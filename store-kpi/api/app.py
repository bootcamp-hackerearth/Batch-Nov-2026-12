from datetime import datetime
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


if __name__ == "__main__":
    engine, SessionLocal = create_database_session()
    print("Database connection configured successfully.")

    app.run(debug=False)