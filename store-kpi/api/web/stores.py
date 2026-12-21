
from datetime import date, timedelta

from flask import Blueprint, jsonify, request, current_app
from sqlalchemy import select

from comparison.fair import fair_comparison

from database.db_models import (
    StoreModel,
    KPIValueModel,
    KPIDefinitionModel
)

stores_bp = Blueprint("stores", __name__)


# ==========================================
# 1. VALIDATION FUNCTIONS
# ==========================================

def validate_business_date(requested_date):

    if not requested_date:
        return None, "date query parameter is required", 400

    try:
        business_date = date.fromisoformat(requested_date)

    except ValueError:
        return None, "Invalid date format. Use YYYY-MM-DD", 400

    if business_date >= date.today():
        return None, "Only completed business dates are allowed", 422

    return business_date, None, None


def validate_trend_parameters(kpi_id, requested_days):

    if not kpi_id:
        return None, None, "kpi query parameter is required", 400

    try:
        days = int(requested_days)

    except (ValueError, TypeError):
        return None, None, "days must be an integer", 400

    if days <= 0:
        return None, None, "days must be greater than zero", 400

    return kpi_id, days, None, None


# ==========================================
# 2. RESPONSE HELPERS
# ==========================================

def success(data, message="Success"):

    return jsonify({
        "success": True,
        "message": message,
        "data": data
    }), 200


def failure(message, status_code):

    return jsonify({
        "success": False,
        "message": message
    }), status_code


# ==========================================
# 3. GET STORE KPIs
# ==========================================

@stores_bp.route(
    "/<store_id>/kpis",
    methods=["GET"]
)
def get_store_kpis(store_id):

    # 1. Validate business date

    requested_date = request.args.get("date")

    business_date, error_message, status_code = (
        validate_business_date(requested_date)
    )

    if error_message:
        return failure(error_message, status_code)

    # 2. Open database session

    with current_app.config["SESSION_FACTORY"]() as session:

        # 3. Check whether store exists

        store = session.get(StoreModel, store_id)

        if store is None:
            return failure("Unknown store", 404)

        # 4. Retrieve KPI values and definitions

        statement = (
            select(
                KPIValueModel.kpi_id,
                KPIValueModel.kpi_version,
                KPIDefinitionModel.name,
                KPIValueModel.value,
                KPIDefinitionModel.unit,
                KPIValueModel.status,
                KPIValueModel.computed_at
            )
            .join(
                KPIDefinitionModel,
                (
                    KPIValueModel.kpi_id
                    == KPIDefinitionModel.kpi_id
                )
                &
                (
                    KPIValueModel.kpi_version
                    == KPIDefinitionModel.version
                )
            )
            .where(
                KPIValueModel.store_id == store_id,
                KPIValueModel.business_date == business_date
            )
            .order_by(KPIValueModel.kpi_id)
        )

        results = session.execute(statement).all()

        # 5. Prepare response

        kpis = []

        for row in results:

            kpis.append({
                "kpi_id": row.kpi_id,
                "version": row.kpi_version,
                "name": row.name,
                "value": (
                    float(row.value)
                    if row.value is not None
                    else None
                ),
                "unit": row.unit,
                "status": row.status,
                "computed_at": (
                    row.computed_at.isoformat()
                    if row.computed_at is not None
                    else None
                )
            })

        # 6. Return response

        return success(
            {
                "store_id": store_id,
                "date": business_date.isoformat(),
                "kpis": kpis
            },
            "Store KPIs retrieved successfully"
        )


# ==========================================
# 4. GET STORE KPI TREND
# ==========================================

@stores_bp.route(
    "/<store_id>/trend",
    methods=["GET"]
)
def get_store_trend(store_id):

    # 1. Get query parameters

    kpi_id = request.args.get("kpi")
    requested_days = request.args.get("days", "7")

    # 2. Validate query parameters

    kpi_id, days, error_message, status_code = (
        validate_trend_parameters(kpi_id, requested_days)
    )

    if error_message:
        return failure(error_message, status_code)

    # 3. Calculate date range

    end_date = date.today() - timedelta(days=1)
    start_date = end_date - timedelta(days=days - 1)

    # 4. Open database session

    with current_app.config["SESSION_FACTORY"]() as session:

        # 5. Check whether store exists

        store = session.get(StoreModel, store_id)

        if store is None:
            return failure("Unknown store", 404)

        # 6. Check whether KPI exists

        kpi_statement = (
            select(KPIDefinitionModel.kpi_id)
            .where(
                KPIDefinitionModel.kpi_id == kpi_id
            )
        )

        kpi = session.execute(kpi_statement).first()

        if kpi is None:
            return failure("Unknown KPI", 404)

        # 7. Retrieve historical KPI values

        trend_statement = (
            select(
                KPIValueModel.business_date,
                KPIValueModel.value,
                KPIValueModel.status
            )
            .where(
                KPIValueModel.store_id == store_id,
                KPIValueModel.kpi_id == kpi_id,
                KPIValueModel.business_date >= start_date,
                KPIValueModel.business_date <= end_date
            )
            .order_by(
                KPIValueModel.business_date.asc()
            )
        )

        results = session.execute(trend_statement).all()

        # 8. Prepare response

        trend = []

        for row in results:

            trend.append({
                "date": row.business_date.isoformat(),
                "value": (
                    float(row.value)
                    if row.value is not None
                    else None
                ),
                "status": row.status
            })

        # 9. Return response

        return success(
            {
                "store_id": store_id,
                "kpi_id": kpi_id,
                "days": days,
                "trend": trend
            },
            "Store KPI trend retrieved successfully"
        )


# ==========================================
# 5. GET STORE FAIR COMPARISON
# ==========================================

@stores_bp.route(
    "/<store_id>/comparison",
    methods=["GET"]
)
def get_store_comparison(store_id):

    # 1. Validate business date

    requested_date = request.args.get("date")

    business_date, error_message, status_code = (
        validate_business_date(requested_date)
    )

    if error_message:
        return failure(error_message, status_code)

    # 2. Open database session

    with current_app.config["SESSION_FACTORY"]() as session:

        # 3. Check whether requested store exists

        store = session.get(StoreModel, store_id)

        if store is None:
            return failure("Unknown store", 404)

        # 4. Retrieve all stores belonging to same format

        stores = session.scalars(
            select(StoreModel).where(
                StoreModel.format == store.format
            )
        ).all()

        # 5. Check minimum store requirement

        if len(stores) < 3:
            return failure(
                "Format has fewer than 3 stores",
                404
            )

        # 6. Find KPI definitions effective on requested date

        definitions = session.scalars(
            select(KPIDefinitionModel)
            .where(
                KPIDefinitionModel.effective_from <= business_date
            )
            .order_by(
                KPIDefinitionModel.kpi_id,
                KPIDefinitionModel.effective_from.desc(),
                KPIDefinitionModel.version.desc()
            )
        ).all()

        # Keep the latest effective definition for each KPI

        active_versions = {}

        for definition in definitions:

            if definition.kpi_id not in active_versions:
                active_versions[definition.kpi_id] = definition.version

        # 7. Retrieve KPI values for selected stores and date

        computed_values = session.scalars(
            select(KPIValueModel).where(
                KPIValueModel.store_id.in_(
                    [item.store_id for item in stores]
                ),
                KPIValueModel.business_date == business_date
            )
        ).all()

        # 8. Calculate comparison for each active KPI

        comparison = []

        for kpi_id, version in active_versions.items():

            # Keep only the correct KPI version

            kpi_records = [
                result for result in computed_values
                if (
                    result.kpi_id == kpi_id
                    and result.kpi_version == version
                )
            ]

            result = fair_comparison(
                stores=stores,
                computed_values=kpi_records,
                kpi_id=kpi_id,
                business_date=business_date
            )

            format_result = result.get(store.format)

            if not format_result or not format_result["available"]:
                continue

            index = format_result["results"].get(store_id)

            if index is None:
                continue

            comparison.append({
                "kpi_id": kpi_id,
                "index": float(index)
            })

        # 9. Return API response

        return success(
            {
                "store_id": store_id,
                "date": business_date.isoformat(),
                "format": store.format,
                "comparison": comparison
            },
            "Store comparison retrieved successfully"
        )
