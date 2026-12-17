from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from db.models.kpi_definition import KpiDefinitionModel
from db.models.kpi_value import KpiValueModel
from db.models.store import StoreModel
from db.models.target import TargetModel

router = APIRouter(prefix="/api/v1/stores", tags=["stores"])


class DailyKpiItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kpi_id: str
    version: int
    value: Decimal
    status: str
    target_value: Decimal | None = None


class StoreDailyKpisResponse(BaseModel):
    store_id: str
    business_date: date
    kpis: list[DailyKpiItem]


def get_db():
    """Replace or override this dependency with your project's SessionLocal generator."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from db.base import Base

    engine = create_engine("sqlite:///./store_kpi.db", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _today_business_date() -> date:
    try:
        return datetime.now(ZoneInfo("Asia/Kolkata")).date()
    except ZoneInfoNotFoundError:
        return date.today()


@router.get("/{store_id}/kpis", response_model=StoreDailyKpisResponse)
def get_store_daily_kpis(
    store_id: str,
    kpi_date: date = Query(..., alias="date", description="Business date (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
) -> StoreDailyKpisResponse:
    if kpi_date > _today_business_date():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Date {kpi_date.isoformat()} cannot be in the future.",
        )

    store = db.scalar(select(StoreModel).where(StoreModel.store_id == store_id))
    if store is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Store '{store_id}' not found.",
        )

    kpi_rows = db.scalars(
        select(KpiValueModel)
        .where(
            and_(
                KpiValueModel.store_id == store_id,
                KpiValueModel.business_date == kpi_date,
            )
        )
        .order_by(KpiValueModel.kpi_id, KpiValueModel.version.desc())
    ).all()

    target_rows = db.scalars(
        select(TargetModel).where(
            and_(
                TargetModel.store_id == store_id,
                TargetModel.period_start <= kpi_date,
                TargetModel.period_end >= kpi_date,
            )
        )
    ).all()
    targets_by_kpi: dict[str, Decimal] = {row.kpi_id: row.target_value for row in target_rows}

    items = [
        DailyKpiItem(
            kpi_id=row.kpi_id,
            version=row.version,
            value=row.value,
            status=row.status,
            target_value=targets_by_kpi.get(row.kpi_id),
        )
        for row in kpi_rows
    ]

    return StoreDailyKpisResponse(
        store_id=store_id,
        business_date=kpi_date,
        kpis=items,
    )
class TrendPoint(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    business_date: date
    version: int
    value: Decimal
    status: str


class StoreKpiTrendResponse(BaseModel):
    store_id: str
    kpi_id: str
    days: int
    points: list[TrendPoint]


@router.get("/{store_id}/trend", response_model=StoreKpiTrendResponse)
def get_store_kpi_trend(
    store_id: str,
    kpi: str = Query(..., min_length=1, description="KPI identifier"),
    days: int = Query(7, ge=1, le=365, description="Lookback window in days"),
    db: Session = Depends(get_db),
) -> StoreKpiTrendResponse:
    store = db.scalar(select(StoreModel).where(StoreModel.store_id == store_id))
    if store is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Store '{store_id}' not found.",
        )

    kpi_def = db.scalar(
        select(KpiDefinitionModel).where(KpiDefinitionModel.kpi_id == kpi)
    )
    if kpi_def is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"KPI '{kpi}' not found.",
        )

    end_date = _today_business_date()
    start_date = end_date - timedelta(days=days - 1)

    rows = db.scalars(
        select(KpiValueModel)
        .where(
            and_(
                KpiValueModel.store_id == store_id,
                KpiValueModel.kpi_id == kpi,
                KpiValueModel.business_date >= start_date,
                KpiValueModel.business_date <= end_date,
            )
        )
        .order_by(KpiValueModel.business_date.asc(), KpiValueModel.version.desc())
    ).all()

    latest_by_date: dict[date, KpiValueModel] = {}
    for row in rows:
        if row.business_date not in latest_by_date:
            latest_by_date[row.business_date] = row

    points = [
        TrendPoint(
            business_date=biz_date,
            version=row.version,
            value=row.value,
            status=row.status,
        )
        for biz_date, row in sorted(latest_by_date.items())
    ]

    return StoreKpiTrendResponse(
        store_id=store_id,
        kpi_id=kpi,
        days=days,
        points=points,
    )
class StoreComparisonItem(BaseModel):
    kpi_id: str
    version: int
    store_value: Decimal
    format_avg: Decimal
    format_index: Decimal
    status: str


class StoreComparisonResponse(BaseModel):
    store_id: str
    format: str
    format_store_count: int
    business_date: date
    comparisons: list[StoreComparisonItem]


@router.get("/{store_id}/comparison", response_model=StoreComparisonResponse)
def get_store_format_comparison(
    store_id: str,
    target_date: date | None = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
) -> StoreComparisonResponse:
    store = db.scalar(select(StoreModel).where(StoreModel.store_id == store_id))
    if store is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Store '{store_id}' not found.",
        )

    kpi_date = target_date or _today_business_date()
    if kpi_date > _today_business_date():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Future business dates are not allowed.",
        )

    format_stores = db.scalars(
        select(StoreModel).where(StoreModel.format == store.format)
    ).all()
    if len(format_stores) < 3:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Format '{store.format}' has fewer than 3 stores ({len(format_stores)} found).",
        )

    format_store_ids = [s.store_id for s in format_stores]

    rows = db.scalars(
        select(KpiValueModel)
        .where(
            and_(
                KpiValueModel.store_id.in_(format_store_ids),
                KpiValueModel.business_date == kpi_date,
            )
        )
        .order_by(KpiValueModel.version.desc())
    ).all()

    latest_by_store_kpi: dict[tuple[str, str], KpiValueModel] = {}
    for row in rows:
        key = (row.store_id, row.kpi_id)
        if key not in latest_by_store_kpi:
            latest_by_store_kpi[key] = row

    values_by_kpi: dict[str, list[Decimal]] = {}
    for (_, kpi_id), row in latest_by_store_kpi.items():
        values_by_kpi.setdefault(kpi_id, []).append(Decimal(str(row.value)))

    comparisons: list[StoreComparisonItem] = []
    for kpi_id in sorted(values_by_kpi.keys()):
        store_row = latest_by_store_kpi.get((store_id, kpi_id))
        if store_row is None:
            continue
        store_val = Decimal(str(store_row.value))
        kpi_vals = values_by_kpi[kpi_id]
        fmt_avg = (sum(kpi_vals, Decimal("0")) / Decimal(len(kpi_vals))).quantize(
            Decimal("0.000001")
        )
        fmt_index = (
            ((store_val / fmt_avg) * Decimal("100")).quantize(Decimal("0.01"))
            if fmt_avg != 0
            else Decimal("0.00")
        )
        comparisons.append(
            StoreComparisonItem(
                kpi_id=kpi_id,
                version=store_row.version,
                store_value=store_val,
                format_avg=fmt_avg,
                format_index=fmt_index,
                status=store_row.status,
            )
        )

    return StoreComparisonResponse(
        store_id=store_id,
        format=store.format,
        format_store_count=len(format_stores),
        business_date=kpi_date,
        comparisons=comparisons,
    )