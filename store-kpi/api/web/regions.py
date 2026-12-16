
from datetime import date

from flask import Blueprint, jsonify, request
from sqlalchemy import select, func

from database.connection import SessionLocal
from database.db_models import (
    StoreModel,
    KPIValueModel,
    KPIDefinitionModel
)

regions_bp = Blueprint("regions", __name__)


# ==========================================
# 1. VALIDATION FUNCTIONS
# ==========================================

def validate_ranking_parameters(kpi_id):

    if not kpi_id:
        return None, "kpi query parameter is required", 400

    return kpi_id, None, None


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
# 3. GET REGIONAL STORE RANKING
# ==========================================

@regions_bp.route(
    "/<region>/ranking",
    methods=["GET"]
)
def get_region_ranking(region):

    # 1. Get KPI parameter

    kpi_id = request.args.get("kpi")

    # 2. Validate KPI parameter

    kpi_id, error_message, status_code = (
        validate_ranking_parameters(kpi_id)
    )

    if error_message:
        return failure(error_message, status_code)

    # 3. Open database session

    with SessionLocal() as session:

        # 4. Check whether region exists

        region_statement = (
            select(StoreModel.store_id)
            .where(StoreModel.region == region)
            .limit(1)
        )

        region_exists = session.execute(
            region_statement
        ).first()

        if region_exists is None:
            return failure("Unknown region", 404)

        # 5. Check whether KPI exists

        kpi_statement = (
            select(KPIDefinitionModel)
            .where(
                KPIDefinitionModel.kpi_id == kpi_id
            )
            .order_by(
                KPIDefinitionModel.version.desc()
            )
        )

        kpi_definition = session.execute(
            kpi_statement
        ).scalars().first()

        if kpi_definition is None:
            return failure("Unknown KPI", 404)

        # 6. Get KPI definition version and ranking direction

        kpi_version = kpi_definition.version
        higher_is_better = kpi_definition.higher_is_better

        # 7. Find the latest completed business date
        # for this KPI version in this region

        latest_date_statement = (
            select(
                func.max(KPIValueModel.business_date)
            )
            .join(
                StoreModel,
                StoreModel.store_id == KPIValueModel.store_id
            )
            .where(
                StoreModel.region == region,
                KPIValueModel.kpi_id == kpi_id,
                KPIValueModel.kpi_version == kpi_version,
                KPIValueModel.business_date < date.today(),
                KPIValueModel.value.is_not(None)
            )
        )

        latest_date = session.execute(
            latest_date_statement
        ).scalar_one_or_none()

        if latest_date is None:
            return success(
                {
                    "region": region,
                    "kpi_id": kpi_id,
                    "ranking": []
                },
                "No KPI data available for this region"
            )

        # 8. Retrieve KPI values for all stores
        # on the same business date

        ranking_statement = (
            select(
                KPIValueModel.store_id,
                KPIValueModel.value
            )
            .join(
                StoreModel,
                StoreModel.store_id == KPIValueModel.store_id
            )
            .where(
                StoreModel.region == region,
                KPIValueModel.kpi_id == kpi_id,
                KPIValueModel.kpi_version == kpi_version,
                KPIValueModel.business_date == latest_date,
                KPIValueModel.value.is_not(None)
            )
        )

        results = session.execute(
            ranking_statement
        ).all()

        # 9. Sort according to KPI direction

        sorted_results = sorted(
            results,
            key=lambda row: row.value,
            reverse=higher_is_better
        )

        # 10. Assign ranks
        # Equal values receive the same rank.

        ranking = []
        previous_value = None
        current_rank = None

        for index, row in enumerate(sorted_results):

            if index == 0 or row.value != previous_value:
                current_rank = index + 1

            ranking.append({
                "store_id": row.store_id,
                "value": float(row.value),
                "rank": current_rank
            })

            previous_value = row.value

        # 11. Return response

        return success(
            {
                "region": region,
                "kpi_id": kpi_id,
                "business_date": latest_date.isoformat(),
                "ranking": ranking
            },
            "Regional store ranking retrieved successfully"
        )
