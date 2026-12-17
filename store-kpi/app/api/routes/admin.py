from flask import Blueprint, request, jsonify
from sqlalchemy import select, func
from datetime import date, datetime

from database_config import SessionLocal
from app.models.kpi_definition import KPIDefinitionModel

from app.models.kpi_definition import KPIDefinitionModel
from app.models.kpi_value import KPIValueModel
from app.models.store import StoreModel
from app.models.store_daily_input import StoreDailyInputModel
from app.models.target import TargetModel

from metrics.exceptions import UnsupportedKPISource, StoreMismatchError
from metrics.status import _determine_status
from metrics.compute import compute_kpi

from app.admin_auth import admin_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/kpi-definitions", methods=["POST"])
def add_kpi_definition():
    """
    Add a new version of a KPI definition.
    """

    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON request body is required"}), 400

    required_fields = [
        "kpi_id",
        "name",
        "formula",
        "numerator_source",
        "denominator_source",
        "unit",
        "higher_is_better",
        "owner",
        "effective_from"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"{field} is required"}), 400

    # Validate effective_from date
    try:
        effective_from = date.fromisoformat(data["effective_from"])
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid effective_from date. Use YYYY-MM-DD"}), 400

    with SessionLocal() as session:

        # Get the latest existing KPI definition
        latest_definition = session.execute(
            select(KPIDefinitionModel)
            .where(KPIDefinitionModel.kpi_id == data["kpi_id"])
            .order_by(
                KPIDefinitionModel.effective_from.desc()
            )
        ).scalars().first()

        # Reject duplicate or historical effective dates
        if latest_definition and effective_from <= latest_definition.effective_from:
            return jsonify({
                "error": "Effective date must be later than the existing version"
            }), 409

        # Generate the next version number
        latest_version = session.execute(
            select(func.max(KPIDefinitionModel.version))
            .where(KPIDefinitionModel.kpi_id == data["kpi_id"])
        ).scalar()

        new_version = (latest_version or 0) + 1

        # Create the new KPI definition
        new_kpi = KPIDefinitionModel(
            kpi_id=data["kpi_id"],
            version=new_version,
            name=data["name"],
            formula=data["formula"],
            numerator_source=data["numerator_source"],
            denominator_source=data["denominator_source"],
            unit=data["unit"],
            higher_is_better=data["higher_is_better"],
            owner=data["owner"],
            effective_from=effective_from
        )

        session.add(new_kpi)
        session.commit()

        return jsonify({
            "message": "KPI version created successfully",
            "kpi_id": new_kpi.kpi_id,
            "version": new_kpi.version
        }), 201




@admin_bp.route("/restatements", methods=["POST"])
@admin_required
def restate_kpis():

    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON request body is required"}), 400

    if "kpi_id" not in data or "version" not in data:
        return jsonify({"error": "kpi_id and version are required"}), 400

    kpi_id = data["kpi_id"]
    version = data["version"]

    if not isinstance(kpi_id, str) or not kpi_id.strip():
        return jsonify({"error": "Invalid kpi_id"}), 400

    if not isinstance(version, int) or isinstance(version, bool) or version <= 0:
        return jsonify({"error": "version must be a positive integer"}), 400

    if "from" not in data or "to" not in data:
        return jsonify({"error": "from and to dates are required"}), 400

    try:
        from_date = date.fromisoformat(data["from"])
        to_date = date.fromisoformat(data["to"])
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400

    if from_date > to_date:
        return jsonify({"error": "from date cannot be later than to date"}), 400

    with SessionLocal() as session:

        # Fetch the requested KPI definition version
        definition = session.execute(
            select(KPIDefinitionModel).where(
                KPIDefinitionModel.kpi_id == kpi_id,
                KPIDefinitionModel.version == version
            )
        ).scalars().first()

        if not definition:
            return jsonify({"error": "KPI definition version not found"}), 404

        # Fetch daily inputs within the requested date range
        daily_inputs = session.execute(
            select(StoreDailyInputModel).where(
                StoreDailyInputModel.business_date >= from_date,
                StoreDailyInputModel.business_date <= to_date
            )
        ).scalars().all()

        # Get the store IDs from the daily inputs
        store_ids = {daily_input.store_id for daily_input in daily_inputs}

        # Fetch the corresponding store details
        stores = session.execute(
            select(StoreModel).where(
                StoreModel.store_id.in_(store_ids)
            )
        ).scalars().all()

        # Create a dictionary for easy store lookup
        stores_by_id = {store.store_id: store for store in stores}

        computed_at = datetime.now()
        records_processed = 0

        for daily_input in daily_inputs:
            store = stores_by_id.get(daily_input.store_id)

            if store is None:
                continue

            result = compute_kpi(
                session=session,
                definition=definition,
                daily_input=daily_input,
                store=store,
                computed_at=computed_at,
                allow_historical=True,
            )

            existing_value = session.get(
                KPIValueModel,
                (
                    result["store_id"],
                    result["business_date"],
                    result["kpi_id"],
                    result["kpi_version"],
                )
            )

            if existing_value:
                existing_value.value = result["value"]
                existing_value.status = result["status"]
                existing_value.computed_at = result["computed_at"]
            else:
                session.add(KPIValueModel(**result))

            records_processed += 1

        session.commit()

        return jsonify({
            "message": "KPI restatement completed successfully",
            "kpi_id": kpi_id,
            "version": version,
            "records_processed": records_processed
        }), 200