from flask import Blueprint, request, jsonify
from sqlalchemy import select, func
from datetime import date

from database_config import SessionLocal
from app.models.kpi_definition import KPIDefinitionModel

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