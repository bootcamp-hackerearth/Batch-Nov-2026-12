from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.routes.stores import get_db
from db.models.kpi_definition import KpiDefinitionModel
from db.models.kpi_value import KpiValueModel
from db.models.store import StoreModel

router = APIRouter(prefix="/api/v1/regions", tags=["regions"])


class StoreRankingItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rank: int
    store_id: str
    store_name: str
    value: Decimal
    version: int


class RegionRankingResponse(BaseModel):
    region: str
    kpi_id: str
    rankings: list[StoreRankingItem]


@router.get("/{region}/ranking", response_model=RegionRankingResponse)
def get_region_ranking(
    region: str,
    kpi: str = Query("in_stock_rate", min_length=1, description="KPI identifier"),
    db: Session = Depends(get_db),
) -> RegionRankingResponse:
    kpi_def = db.scalar(
        select(KpiDefinitionModel).where(KpiDefinitionModel.kpi_id == kpi)
    )
    if kpi_def is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"KPI '{kpi}' not found.",
        )

    region_stores = db.scalars(
        select(StoreModel).where(StoreModel.region == region)
    ).all()
    if not region_stores:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Region '{region}' not found.",
        )

    store_map: dict[str, StoreModel] = {s.store_id: s for s in region_stores}

    # Pick latest business_date (and highest version on that date) per store for this KPI
    latest_date_subq = (
        select(
            KpiValueModel.store_id,
            func.max(KpiValueModel.business_date).label("max_date"),
        )
        .where(
            KpiValueModel.store_id.in_(store_map.keys()),
            KpiValueModel.kpi_id == kpi,
        )
        .group_by(KpiValueModel.store_id)
        .subquery()
    )

    candidate_rows = db.scalars(
        select(KpiValueModel)
        .join(
            latest_date_subq,
            (KpiValueModel.store_id == latest_date_subq.c.store_id)
            & (KpiValueModel.business_date == latest_date_subq.c.max_date),
        )
        .where(KpiValueModel.kpi_id == kpi)
        .order_by(KpiValueModel.version.desc())
    ).all()

    latest_row_by_store: dict[str, KpiValueModel] = {}
    for row in candidate_rows:
        if row.store_id not in latest_row_by_store:
            latest_row_by_store[row.store_id] = row

    reverse_sort = True
    direction = getattr(kpi_def, "direction", None) or getattr(kpi_def, "polarity", None)
    if isinstance(direction, str) and "lower" in direction.lower():
        reverse_sort = False

    sorted_entries = sorted(
        latest_row_by_store.items(),
        key=lambda item: item[1].value,
        reverse=reverse_sort,
    )

    rankings = [
        StoreRankingItem(
            rank=idx,
            store_id=store_id,
            store_name=store_map[store_id].name,
            value=row.value,
            version=row.version,
        )
        for idx, (store_id, row) in enumerate(sorted_entries, start=1)
    ]

    return RegionRankingResponse(
        region=region,
        kpi_id=kpi,
        rankings=rankings,
    )