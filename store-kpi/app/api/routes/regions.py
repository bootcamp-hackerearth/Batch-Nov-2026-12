from flask import Blueprint, request, jsonify

from database_config import SessionLocal
from app.models.store import StoreModel
from app.models.kpi_value import KPIValueModel
from app.models.kpi_definition import KPIDefinitionModel

from sqlalchemy import select, func

regions_bp = Blueprint("regions", __name__)


@regions_bp.route("/<region>/ranking", methods=["GET"])
def get_region_ranking(region):
    """Return KPI-based rankings of stores within a region."""

    kpi_name = request.args.get("kpi")

    if not kpi_name:
        return jsonify({"error": "KPI parameter is required"}), 400

    with SessionLocal() as session:

        # Find stores in the requested region
        query = select(StoreModel).where(
            StoreModel.region == region
        )
        stores = session.execute(query).scalars().all()

        if not stores:
            return jsonify({"error": "Unknown region"}), 404

        # Find the KPI definition
        kpi_query = select(KPIDefinitionModel).where(
            KPIDefinitionModel.name == kpi_name
        )
        kpi = session.execute(kpi_query).scalars().first()

        if kpi is None:
            return jsonify({"error": "Unknown KPI"}), 404

        kpi_id = kpi.kpi_id
        store_ids = [store.store_id for store in stores]

        # Find the latest date common to all stores
        date_query = (
            select(KPIValueModel.business_date)
            .where(
                KPIValueModel.store_id.in_(store_ids),
                KPIValueModel.kpi_id == kpi_id
            )
            .group_by(KPIValueModel.business_date)
            .having(
                func.count(func.distinct(KPIValueModel.store_id)) == len(store_ids)
            )
            .order_by(KPIValueModel.business_date.desc())
        )

        latest_date = session.execute(date_query).scalars().first()

        if latest_date is None:
            return jsonify({"error": "No common KPI data available"}), 404

        # Fetch and sort KPI values
        values_query = (
            select(KPIValueModel)
            .where(
                KPIValueModel.store_id.in_(store_ids),
                KPIValueModel.kpi_id == kpi_id,
                KPIValueModel.business_date == latest_date
            )
            .order_by(
                KPIValueModel.value.is_(None).asc(),
                KPIValueModel.value.desc()
                if kpi.higher_is_better
                else KPIValueModel.value.asc()
            )
        )

        records = session.execute(values_query).scalars().all()

        # Assign competition ranks
        ranking = []
        previous_value = None
        previous_rank = None
        position = 0

        for item in records:

            if item.value is None:
                ranking.append({
                    "store_id": item.store_id,
                    "value": None,
                    "rank": None
                })
                continue

            position += 1

            if item.value == previous_value:
                rank = previous_rank
            else:
                rank = position

            ranking.append({
                "store_id": item.store_id,
                "value": float(item.value),
                "rank": rank
            })

            previous_value = item.value
            previous_rank = rank

        return jsonify({
            "region": region,
            "kpi": kpi_name,
            "business_date": latest_date.isoformat(),
            "ranking": ranking
        }), 200
