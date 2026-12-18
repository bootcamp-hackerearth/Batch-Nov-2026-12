from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Flask, request, jsonify

from database.connection import create_database_session
from database.store_models import StoreModel
from database.kpi_value_model import KPIValueModel
from database.kpi_definition_model import KPIDefinitionModel

from comparison.fair import calculate_format_index
from config import MIN_FORMAT_STORES
from catalogue.kpi_catalogue import KPI_CATALOGUE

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



@app.route("/api/v1/stores/<store_id>/comparison", methods=["GET"])
def get_store_comparison(store_id):

    date_string = request.args.get("date")

    if not date_string:
        return jsonify({"error": "Date parameter is required"}), 400

    try:
        business_date = datetime.strptime(
            date_string, "%Y-%m-%d"
        ).date()
    except ValueError:
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400

    session = SessionLocal()

    try:
        store = session.query(StoreModel).filter_by(
            store_id=store_id
        ).first()

        if store is None:
            return jsonify({"error": "Store not found"}), 404

        format_stores = session.query(StoreModel).filter_by(
            format=store.format
        ).all()

        format_store_count = len(format_stores)

        if format_store_count < MIN_FORMAT_STORES:
            return jsonify({
                "error": "Not enough stores for fair comparison"
            }), 404

        store_ids = [item.store_id for item in format_stores]

        results = (
            session.query(KPIValueModel, StoreModel)
            .join(
                StoreModel,
                KPIValueModel.store_id == StoreModel.store_id
            )
            .filter(
                KPIValueModel.store_id.in_(store_ids),
                KPIValueModel.business_date == business_date
            )
            .all()
        )

        format_values = {}

        for kpi_value, result_store in results:
            if kpi_value.kpi_id not in format_values:
                format_values[kpi_value.kpi_id] = {}

            format_values[kpi_value.kpi_id][result_store.store_id] = (
                float(kpi_value.value)
                if kpi_value.value is not None else None
            )

        response = []

        for kpi_id, store_values in format_values.items():

            if store_id not in store_values:
                continue

            store_value = store_values[store_id]
            values = list(store_values.values())

            index_value = calculate_format_index(
                store_value,
                values,
                format_store_count
            )

            response.append({
                "kpi_id": kpi_id,
                "index": (
                    float(index_value)
                    if index_value is not None else None
                )
            })

        return jsonify(response), 200

    finally:
        session.close()


@app.route("/api/v1/admin/kpi-definitions", methods=["POST"])
def add_kpi_definition():

    data = request.get_json(silent=True)

    if data is None:
        return jsonify({"error": "JSON request body is required"}), 400

    required_fields = [
        "kpi_id",
        "formula",
        "effective_from",
        "owner"
    ]

    for field in required_fields:
        if field not in data or not data[field]:
            return jsonify({
                "error": f"{field} is required"
            }), 400

    try:
        effective_from = datetime.strptime(
            data["effective_from"], "%Y-%m-%d"
        ).date()
    except ValueError:
        return jsonify({
            "error": "Invalid effective_from date. Use YYYY-MM-DD"
        }), 400

    # Find the existing KPI definition in the catalogue.
    existing_definitions = [
        definition
        for definition in KPI_CATALOGUE
        if definition.kpi_id == data["kpi_id"]
    ]

    if not existing_definitions:
        return jsonify({"error": "Unknown KPI"}), 404

    # Use the existing definition's metadata.
    base_definition = max(
        existing_definitions,
        key=lambda definition: definition.version
    )

    session = SessionLocal()

    try:
        # Check whether this effective date already exists.
        latest_definition = session.query(
            KPIDefinitionModel
        ).filter_by(
            kpi_id=data["kpi_id"]
        ).order_by(
            KPIDefinitionModel.effective_from.desc()
        ).first()

        if latest_definition and effective_from <= latest_definition.effective_from:
            return jsonify({
                "error": "effective_from must be later than the latest existing version"
            }), 409

        # Determine the highest version already stored.
        database_versions = session.query(
            KPIDefinitionModel.version
        ).filter_by(
            kpi_id=data["kpi_id"]
        ).all()

        existing_versions = [
            definition.version for definition in existing_definitions
        ]

        existing_versions.extend(
            version[0] for version in database_versions
        )

        new_version = max(existing_versions) + 1

        new_definition = KPIDefinitionModel(
            kpi_id=data["kpi_id"],
            version=new_version,
            name=base_definition.name,
            formula=data["formula"],
            unit=base_definition.unit,
            higher_is_better=base_definition.higher_is_better,
            owner=data["owner"],
            effective_from=effective_from
        )

        session.add(new_definition)
        session.commit()

        return jsonify({
            "kpi_id": data["kpi_id"],
            "version": new_version
        }), 201

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


if __name__ == "__main__":
    engine, SessionLocal = create_database_session()
    print("Database connection configured successfully.")

    app.run(debug=False)