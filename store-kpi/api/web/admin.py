
from datetime import date
from decimal import Decimal
from uuid import uuid4

from flask import Blueprint, request, jsonify
from sqlalchemy import select

from database.connection import SessionLocal

from database.db_models import (
    StoreDailyInputModel,
    StoreModel,
    KPIDefinitionModel,
    KPIValueModel,
    TargetModel
)

from metrics.compute import compute_kpi

from services.catalogue_services import (
    create_new_kpi_version,
    KPINotFoundError,
    KPIOverlapError
)


admin_bp = Blueprint("admin", __name__)


def failure(message, status_code):
    return jsonify({
        "success": False,
        "message": message
    }), status_code


# ==========================================
# POST: CREATE NEW KPI VERSION
# ==========================================

@admin_bp.route("/kpi-definitions", methods=["POST"])
def add_kpi_definition():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Valid JSON body required", 400)

    required_fields = [
        "kpi_id",
        "formula",
        "numerator_source",
        "denominator_source",
        "effective_from",
        "owner"
    ]

    for field in required_fields:
        value = data.get(field)

        if not isinstance(value, str) or not value.strip():
            return failure(f"{field} is required", 400)

    try:
        effective_from = date.fromisoformat(
            data["effective_from"]
        )
    except ValueError:
        return failure(
            "Invalid effective_from date. Use YYYY-MM-DD",
            400
        )

    try:
        with SessionLocal() as session:

            new_kpi = create_new_kpi_version(
                session=session,
                kpi_id=data["kpi_id"],
                formula=data["formula"],
                numerator_source=data["numerator_source"],
                denominator_source=data["denominator_source"],
                effective_from=effective_from,
                owner=data["owner"]
            )

            response_data = {
                "kpi_id": new_kpi.kpi_id,
                "version": new_kpi.version
            }

        return jsonify(response_data), 201

    except KPINotFoundError as e:
        return failure(str(e), 404)

    except KPIOverlapError as e:
        return failure(str(e), 409)


# ==========================================
# POST: KPI RESTATEMENT
# ==========================================

@admin_bp.route("/restatements", methods=["POST"])
def create_restatement():

    # 1. Admin authorization

    if request.headers.get("X-User-Role") != "admin":
        return failure("Admin role required", 403)

    # 2. Validate request body

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Valid JSON body required", 400)

    kpi_id = data.get("kpi_id")
    from_date = data.get("from")
    to_date = data.get("to")

    if not all([kpi_id, from_date, to_date]):
        return failure(
            "kpi_id, from and to are required",
            400
        )

    # 3. Validate dates

    try:
        start_date = date.fromisoformat(from_date)
        end_date = date.fromisoformat(to_date)

    except (ValueError, TypeError):
        return failure("Invalid date format", 400)

    if start_date > end_date:
        return failure("Invalid date range", 400)

    if end_date >= date.today():
        return failure(
            "Only completed business dates can be restated",
            422
        )

    # 4. Database operations

    try:
        with SessionLocal.begin() as session:

            # Retrieve daily inputs

            daily_inputs = session.scalars(
                select(StoreDailyInputModel).where(
                    StoreDailyInputModel.business_date >= start_date,
                    StoreDailyInputModel.business_date <= end_date
                ).order_by(
                    StoreDailyInputModel.business_date
                )
            ).all()

            if not daily_inputs:
                return failure(
                    "No daily inputs found",
                    404
                )

            computed_count = 0

            # Process each daily input

            for raw_input in daily_inputs:

                # Retrieve store

                store = session.get(
                    StoreModel,
                    raw_input.store_id
                )

                if store is None:
                    continue

                # Retrieve applicable KPI version

                kpi = session.scalars(
                    select(KPIDefinitionModel)
                    .where(
                        KPIDefinitionModel.kpi_id == kpi_id,
                        KPIDefinitionModel.effective_from
                        <= raw_input.business_date
                    )
                    .order_by(
                        KPIDefinitionModel.effective_from.desc(),
                        KPIDefinitionModel.version.desc()
                    )
                ).first()

                if kpi is None:
                    continue

                # Retrieve matching targets

                target_month = raw_input.business_date.replace(
                    day=1
                )

                targets = session.scalars(
                    select(TargetModel).where(
                        TargetModel.format == store.format,
                        TargetModel.month == target_month,
                        TargetModel.kpi_id == kpi_id
                    )
                ).all()

                # Compute KPI using compute.py

                result = compute_kpi(
                    raw_input=raw_input,
                    store=store,
                    kpi=kpi,
                    targets=targets
                )

                # Insert computed result into database

                record = KPIValueModel(
                    store_id=result["store_id"],
                    business_date=result["business_date"],
                    kpi_id=result["kpi_id"],
                    kpi_version=result["kpi_version"],
                    value=(
                        Decimal(str(result["value"]))
                        if result["value"] is not None
                        else None
                    ),
                    status=result["status"],
                    computed_at=result["computed_at"]
                )

                session.merge(record)

                computed_count += 1

            # Commit is handled by SessionLocal.begin()

        # 5. Return response

        return jsonify({
            "job_id": str(uuid4()),
            "kpi_id": kpi_id,
            "records_recomputed": computed_count
        }), 202

    except ValueError as e:
        return failure(str(e), 422)

    except Exception:
        return failure("Restatement failed", 500)