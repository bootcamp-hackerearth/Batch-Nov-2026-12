from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from api.routes.stores import get_db
from db.models.kpi_definition import KpiDefinitionModel
from db.models.kpi_value import KpiValueModel
from db.models.store_daily_input import StoreDailyInputModel

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

class KpiDefinitionCreate(BaseModel):
    kpi_id: str = Field(..., min_length=1)
    version: int = Field(..., ge=1)
    name: str = Field(..., min_length=1)
    formula_text: str = Field(..., min_length=1)
    unit: str = Field(..., min_length=1)
    higher_is_better: bool = True
    owner: str = Field(..., min_length=1)
    effective_from: date
    effective_to: date | None = None


class KpiDefinitionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kpi_id: str
    version: int
    name: str
    formula_text: str
    unit: str
    higher_is_better: bool
    owner: str
    effective_from: date
    effective_to: date | None = None

@router.post(
    "/kpi-definitions",
    response_model=KpiDefinitionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_kpi_definition_version(
    payload: KpiDefinitionCreate,
    db: Session = Depends(get_db),
) -> KpiDefinitionResponse:
    if payload.effective_to is not None and payload.effective_to < payload.effective_from:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="effective_to must be on or after effective_from.",
        )

    existing_version = db.scalar(
        select(KpiDefinitionModel).where(
            and_(
                KpiDefinitionModel.kpi_id == payload.kpi_id,
                KpiDefinitionModel.version == payload.version,
            )
        )
    )
    if existing_version is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"KPI '{payload.kpi_id}' version {payload.version} already exists.",
        )

    # Check if effective_from (or requested window) overlaps any existing version for this kpi_id
    existing_defs = db.scalars(
        select(KpiDefinitionModel).where(KpiDefinitionModel.kpi_id == payload.kpi_id)
    ).all()

    for item in existing_defs:
        item_start = item.effective_from
        item_end = getattr(item, "effective_to", None)

        req_start = payload.effective_from
        req_end = payload.effective_to

        # Two intervals [A_start, A_end] and [B_start, B_end] (None = open/unbounded) overlap iff:
        # (A_end is None or B_start <= A_end) and (B_end is None or A_start <= B_end)
        start_ok = item_end is None or req_start <= item_end
        end_ok = req_end is None or item_start <= req_end
        if start_ok and end_ok:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"effective_from {payload.effective_from} overlaps with existing "
                    f"version {item.version} of KPI '{payload.kpi_id}'."
                ),
            )

    new_def = KpiDefinitionModel(
        kpi_id=payload.kpi_id,
        version=payload.version,
        name=payload.name,
        formula_text=payload.formula_text,
        unit=payload.unit,
        higher_is_better=payload.higher_is_better,
        owner=payload.owner,
        effective_from=payload.effective_from,
    )
    if hasattr(new_def, "effective_to") and payload.effective_to is not None:
        setattr(new_def, "effective_to", payload.effective_to)

    db.add(new_def)
    db.commit()
    db.refresh(new_def)

    return KpiDefinitionResponse.model_validate(new_def)
class RestatementRequest(BaseModel):
    kpi_id: str = Field(..., min_length=1)
    start_date: date
    end_date: date
    new_version: int = Field(..., ge=1)
    store_id: str | None = None


class RestatementResponse(BaseModel):
    kpi_id: str
    start_date: date
    end_date: date
    new_version: int
    recomputed_count: int


def require_admin_role(x_role: str | None = Header(default=None)) -> None:
    if (x_role or "").strip().lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required to perform restatements.",
        )
@router.post(
    "/restatements",
    response_model=RestatementResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_restatement(
    payload: RestatementRequest,
    _: None = Depends(require_admin_role),
    db: Session = Depends(get_db),
) -> RestatementResponse:
    if payload.end_date < payload.start_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="end_date must be on or after start_date.",
        )

    kpi_def = db.scalar(
        select(KpiDefinitionModel).where(
            and_(
                KpiDefinitionModel.kpi_id == payload.kpi_id,
                KpiDefinitionModel.version == payload.new_version,
            )
        )
    )
    if kpi_def is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"KPI definition '{payload.kpi_id}' version {payload.new_version} not found.",
        )

    input_filters = [
        StoreDailyInputModel.business_date >= payload.start_date,
        StoreDailyInputModel.business_date <= payload.end_date,
    ]
    if payload.store_id is not None:
        input_filters.append(StoreDailyInputModel.store_id == payload.store_id)

    daily_inputs = db.scalars(
        select(StoreDailyInputModel).where(and_(*input_filters))
    ).all()

    created_rows: list[KpiValueModel] = []

    if daily_inputs:
        for inp in daily_inputs:
            existing = db.scalar(
                select(KpiValueModel).where(
                    and_(
                        KpiValueModel.store_id == inp.store_id,
                        KpiValueModel.kpi_id == payload.kpi_id,
                        KpiValueModel.version == payload.new_version,
                        KpiValueModel.business_date == inp.business_date,
                    )
                )
            )
            if existing is not None:
                continue

            numerator = Decimal(
                str(
                    getattr(inp, "orders", None)
                    or getattr(inp, "in_stock_skus", None)
                    or 0
                )
            )
            denominator = Decimal(
                str(
                    getattr(inp, "visits", None)
                    or getattr(inp, "total_skus", None)
                    or 0
                )
            )
            if denominator > 0 and ("rate" in payload.kpi_id or "ratio" in payload.kpi_id):
                computed_val = (numerator / denominator).quantize(Decimal("0.000001"))
            else:
                fallback_src = (
                    getattr(inp, "net_sales", None)
                    or getattr(inp, "sales", None)
                    or numerator
                )
                computed_val = Decimal(str(fallback_src or 0)).quantize(Decimal("0.000001"))

            status_label = "ON_TARGET" if computed_val > 0 else "NO_DATA"
            created_rows.append(
                KpiValueModel(
                    store_id=inp.store_id,
                    kpi_id=payload.kpi_id,
                    version=payload.new_version,
                    business_date=inp.business_date,
                    value=computed_val,
                    status=status_label,
                )
            )
    else:
        val_filters = [
            KpiValueModel.kpi_id == payload.kpi_id,
            KpiValueModel.business_date >= payload.start_date,
            KpiValueModel.business_date <= payload.end_date,
        ]
        if payload.store_id is not None:
            val_filters.append(KpiValueModel.store_id == payload.store_id)

        source_vals = db.scalars(
            select(KpiValueModel)
            .where(and_(*val_filters))
            .order_by(KpiValueModel.version.desc())
        ).all()

        seen_keys: set[tuple[str, date]] = set()
        for src in source_vals:
            key = (src.store_id, src.business_date)
            if key in seen_keys:
                continue
            seen_keys.add(key)

            existing = db.scalar(
                select(KpiValueModel).where(
                    and_(
                        KpiValueModel.store_id == src.store_id,
                        KpiValueModel.kpi_id == payload.kpi_id,
                        KpiValueModel.version == payload.new_version,
                        KpiValueModel.business_date == src.business_date,
                    )
                )
            )
            if existing is not None:
                continue

            created_rows.append(
                KpiValueModel(
                    store_id=src.store_id,
                    kpi_id=payload.kpi_id,
                    version=payload.new_version,
                    business_date=src.business_date,
                    value=Decimal(str(src.value)),
                    status=src.status,
                )
            )

    if created_rows:
        db.add_all(created_rows)
        db.commit()

    return RestatementResponse(
        kpi_id=payload.kpi_id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        new_version=payload.new_version,
        recomputed_count=len(created_rows),
    )