from datetime import date, datetime, timedelta
from statistics import median
from typing import Any, Callable, Dict, List, Optional

from flask import Blueprint, Flask, current_app, jsonify, request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from catalogue import KPICatalogue, KPIDefinition, create_standard_catalogue
from config import settings
from db.models import (
    KPIDefinitionORM,
    KPIValueORM,
    StoreDailyInputORM,
    StoreORM,
    TargetORM,
)
from db.session import SessionLocal
from metrics import KPIValue, Target, TargetBook, apply_targets, run_kpi_computation
from metrics.compute import assert_completed_business_day
from pipeline import Store, StoreDailyInput, resolve_trading_date

api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")

KPI_ALIASES: Dict[str, str] = {
    "in_stock_rate": "AVAILABILITY_PCT",
    "availability_pct": "AVAILABILITY_PCT",
    "net_sales": "NET_SALES",
    "atv": "ATV",
    "conversion_rate": "CONVERSION_RATE",
    "labour_cost_pct": "LABOUR_COST_PCT",
    "shrinkage_pct": "SHRINKAGE_PCT",
    "sales_per_sqft": "SALES_PER_SQFT",
}


def _error_response(
    status_code: int, code: str, message: str, details: Optional[Dict[str, Any]] = None
):
    payload: Dict[str, Any] = {
        "error": {
            "code": code,
            "message": message,
        }
    }
    if details:
        payload["error"]["details"] = details
    return jsonify(payload), status_code


def _normalize_kpi_id(raw_kpi: str) -> str:
    cleaned = raw_kpi.strip()
    return KPI_ALIASES.get(cleaned.lower(), cleaned.upper())


def _load_catalogue(session: Session) -> KPICatalogue:
    rows = session.scalars(select(KPIDefinitionORM)).all()
    if not rows:
        return create_standard_catalogue(start_date=date(2025, 1, 1))
    cat = KPICatalogue()
    for r in rows:
        cat.add_definition(
            KPIDefinition(
                kpi_id=r.kpi_id,
                version=r.version,
                name=r.name,
                formula=r.formula,
                numerator_source=r.numerator_source,
                denominator_source=r.denominator_source,
                unit=r.unit,
                higher_is_better=r.higher_is_better,
                owner=r.owner,
                effective_from=r.effective_from,
                effective_to=r.effective_to,
            )
        )
    return cat


def _load_target_book_for_months(
    session: Session, store_formats: List[str], months: List[str]
) -> TargetBook:
    if not store_formats or not months:
        return TargetBook([])
    rows = session.scalars(
        select(TargetORM).where(
            TargetORM.format.in_(store_formats),
            TargetORM.month.in_(months),
        )
    ).all()
    return TargetBook(
        [
            Target(
                format=r.format,
                month=r.month,
                kpi_id=r.kpi_id,
                target_value=float(r.target_value),
            )
            for r in rows
        ]
    )


def _to_domain_store(row: StoreORM) -> Store:
    return Store(
        store_id=row.store_id,
        format=row.format,
        selling_area_sqft=float(row.selling_area_sqft),
        region=row.region,
        opened_on=row.opened_on,
    )


def _get_or_compute_store_day(
    session: Session,
    store: Store,
    business_date: date,
    catalogue: KPICatalogue,
    target_book: TargetBook,
    reference_clock: Optional[datetime],
) -> List[KPIValue]:
    existing_rows = session.scalars(
        select(KPIValueORM).where(
            KPIValueORM.store_id == store.store_id,
            KPIValueORM.business_date == business_date,
        )
    ).all()

    if existing_rows:
        latest_by_kpi: Dict[str, KPIValueORM] = {}
        for r in existing_rows:
            prev = latest_by_kpi.get(r.kpi_id)
            if prev is None or r.kpi_version > prev.kpi_version:
                latest_by_kpi[r.kpi_id] = r
        return [
            KPIValue(
                store_id=r.store_id,
                business_date=r.business_date,
                kpi_id=r.kpi_id,
                kpi_version=r.kpi_version,
                value=float(r.value) if r.value is not None else None,
                status=r.status,
                computed_at=r.computed_at,
            )
            for r in latest_by_kpi.values()
        ]

    if not store.is_open_on(business_date):
        return []

    input_row = session.get(StoreDailyInputORM, (store.store_id, business_date))
    daily_inputs = []
    if input_row is not None:
        daily_inputs.append(
            StoreDailyInput(
                store_id=input_row.store_id,
                business_date=input_row.business_date,
                net_sales=(
                    float(input_row.net_sales)
                    if input_row.net_sales is not None
                    else None
                ),
                transactions=input_row.transactions,
                footfall=input_row.footfall,
                labour_cost=(
                    float(input_row.labour_cost)
                    if input_row.labour_cost is not None
                    else None
                ),
                shrink_value=(
                    float(input_row.shrink_value)
                    if input_row.shrink_value is not None
                    else None
                ),
                active_skus=input_row.active_skus,
                in_stock_skus=input_row.in_stock_skus,
                completeness_flags=dict(input_row.completeness_flags or {}),
            )
        )

    raw_kpis = run_kpi_computation(
        business_date=business_date,
        stores=[store],
        daily_inputs=daily_inputs,
        catalogue=catalogue,
        reference_clock=reference_clock,
    )
    scored_kpis = apply_targets(raw_kpis, [store], target_book, catalogue)

    for kv in scored_kpis:
        session.add(
            KPIValueORM(
                store_id=kv.store_id,
                business_date=kv.business_date,
                kpi_id=kv.kpi_id,
                kpi_version=kv.kpi_version,
                value=kv.value,
                status=kv.status,
                computed_at=kv.computed_at,
            )
        )
    session.commit()
    return scored_kpis


@api_v1.get("/stores/<string:store_id>/kpis")
def get_store_daily_kpis(store_id: str):
    session_factory: Callable[[], Session] = current_app.config.get(
        "SESSION_FACTORY", SessionLocal
    )
    reference_clock: Optional[datetime] = current_app.config.get("REFERENCE_CLOCK")

    raw_date = request.args.get("date")
    if raw_date is None or not raw_date.strip():
        business_date = resolve_trading_date(reference_clock)
    else:
        try:
            business_date = date.fromisoformat(raw_date.strip())
        except ValueError:
            return _error_response(
                400,
                "INVALID_DATE_FORMAT",
                f"Invalid 'date' query parameter '{raw_date}'. Expected ISO format YYYY-MM-DD.",
            )

    with session_factory() as session:
        store_row = session.get(StoreORM, store_id)
        if store_row is None:
            return _error_response(
                404,
                "STORE_NOT_FOUND",
                f"Store '{store_id}' does not exist.",
                {"store_id": store_id},
            )

        try:
            assert_completed_business_day(
                business_date, reference_clock=reference_clock
            )
        except ValueError as exc:
            return _error_response(
                422,
                "UNPROCESSABLE_BUSINESS_DATE",
                str(exc),
                {"store_id": store_id, "business_date": business_date.isoformat()},
            )

        store = _to_domain_store(store_row)
        if not store.is_open_on(business_date):
            return _error_response(
                422,
                "STORE_NOT_OPEN",
                f"R-04: Store '{store_id}' had not opened yet on {business_date.isoformat()} (opened_on={store.opened_on.isoformat()}).",
                {
                    "store_id": store_id,
                    "business_date": business_date.isoformat(),
                    "opened_on": store.opened_on.isoformat(),
                },
            )

        catalogue = _load_catalogue(session)
        target_book = _load_target_book_for_months(
            session, [store.format], [business_date.strftime("%Y-%m")]
        )
        scored_kpis = _get_or_compute_store_day(
            session, store, business_date, catalogue, target_book, reference_clock
        )

        kpi_payload = []
        for kv in sorted(scored_kpis, key=lambda x: x.kpi_id):
            defn = catalogue.resolve_for_date(kv.kpi_id, business_date)
            target = target_book.lookup(store.format, business_date, kv.kpi_id)
            kpi_payload.append(
                {
                    "kpi_id": kv.kpi_id,
                    "name": defn.name if defn else kv.kpi_id,
                    "kpi_version": kv.kpi_version,
                    "unit": defn.unit if defn else None,
                    "higher_is_better": defn.higher_is_better if defn else None,
                    "value": kv.value,
                    "target_value": target.target_value if target else None,
                    "status": kv.status,
                    "computed_at": kv.computed_at.isoformat(),
                }
            )

        return (
            jsonify(
                {
                    "store": store.to_dict(),
                    "business_date": business_date.isoformat(),
                    "kpis": kpi_payload,
                    "incomplete_count": sum(
                        1 for item in kpi_payload if item["status"] == "INCOMPLETE"
                    ),
                }
            ),
            200,
        )


@api_v1.get("/stores/<string:store_id>/trend")
def get_store_kpi_trend(store_id: str):
    session_factory: Callable[[], Session] = current_app.config.get(
        "SESSION_FACTORY", SessionLocal
    )
    reference_clock: Optional[datetime] = current_app.config.get("REFERENCE_CLOCK")

    raw_kpi = request.args.get("kpi")
    if raw_kpi is None or not raw_kpi.strip():
        return _error_response(
            400,
            "MISSING_KPI_PARAM",
            "Query parameter 'kpi' is required (e.g., ?kpi=NET_SALES&days=7).",
        )

    raw_days = request.args.get("days", "7")
    try:
        days = int(raw_days)
        if days < 1 or days > 400:
            raise ValueError("days out of bounds")
    except ValueError:
        return _error_response(
            400,
            "INVALID_DAYS_PARAM",
            f"Invalid 'days' parameter '{raw_days}'. Must be an integer between 1 and 400.",
        )

    kpi_id = _normalize_kpi_id(raw_kpi)

    with session_factory() as session:
        store_row = session.get(StoreORM, store_id)
        if store_row is None:
            return _error_response(
                404,
                "STORE_NOT_FOUND",
                f"Store '{store_id}' does not exist.",
                {"store_id": store_id},
            )

        catalogue = _load_catalogue(session)
        if not catalogue.history(kpi_id):
            return _error_response(
                404,
                "KPI_NOT_FOUND",
                f"KPI '{raw_kpi}' is not defined in the governed KPI catalogue.",
                {"kpi": raw_kpi},
            )

        store = _to_domain_store(store_row)
        end_date = resolve_trading_date(reference_clock)
        date_window = [
            end_date - timedelta(days=offset) for offset in range(days - 1, -1, -1)
        ]
        months = sorted({d.strftime("%Y-%m") for d in date_window})
        target_book = _load_target_book_for_months(session, [store.format], months)

        series = []
        for day in date_window:
            day_kpis = _get_or_compute_store_day(
                session, store, day, catalogue, target_book, reference_clock
            )
            match = next((kv for kv in day_kpis if kv.kpi_id == kpi_id), None)
            target = target_book.lookup(store.format, day, kpi_id)
            defn = catalogue.resolve_for_date(kpi_id, day)

            series.append(
                {
                    "business_date": day.isoformat(),
                    "kpi_version": match.kpi_version if match else (defn.version if defn else None),
                    "value": match.value if match else None,
                    "target_value": target.target_value if target else None,
                    "status": match.status if match else "INCOMPLETE",
                }
            )

        latest_defn = catalogue.resolve_for_date(kpi_id, end_date) or catalogue.history(kpi_id)[-1]
        return (
            jsonify(
                {
                    "store_id": store.store_id,
                    "format": store.format,
                    "region": store.region,
                    "kpi_id": kpi_id,
                    "name": latest_defn.name,
                    "unit": latest_defn.unit,
                    "higher_is_better": latest_defn.higher_is_better,
                    "days": days,
                    "start_date": date_window[0].isoformat(),
                    "end_date": end_date.isoformat(),
                    "trend": series,
                }
            ),
            200,
        )


@api_v1.get("/regions/<string:region>/ranking")
def get_region_store_ranking(region: str):
    session_factory: Callable[[], Session] = current_app.config.get(
        "SESSION_FACTORY", SessionLocal
    )
    reference_clock: Optional[datetime] = current_app.config.get("REFERENCE_CLOCK")

    raw_kpi = request.args.get("kpi", "in_stock_rate")
    if not raw_kpi or not raw_kpi.strip():
        return _error_response(
            400,
            "MISSING_KPI_PARAM",
            "Query parameter 'kpi' cannot be empty.",
        )

    raw_date = request.args.get("date")
    if raw_date is None or not raw_date.strip():
        business_date = resolve_trading_date(reference_clock)
    else:
        try:
            business_date = date.fromisoformat(raw_date.strip())
        except ValueError:
            return _error_response(
                400,
                "INVALID_DATE_FORMAT",
                f"Invalid 'date' query parameter '{raw_date}'. Expected ISO format YYYY-MM-DD.",
            )

    kpi_id = _normalize_kpi_id(raw_kpi)

    with session_factory() as session:
        region_rows = session.scalars(
            select(StoreORM).where(func.lower(StoreORM.region) == region.strip().lower())
        ).all()

        if not region_rows:
            return _error_response(
                404,
                "REGION_NOT_FOUND",
                f"Region '{region}' was not found or has no registered stores.",
                {"region": region},
            )

        try:
            assert_completed_business_day(
                business_date, reference_clock=reference_clock
            )
        except ValueError as exc:
            return _error_response(
                422,
                "UNPROCESSABLE_BUSINESS_DATE",
                str(exc),
                {"region": region, "business_date": business_date.isoformat()},
            )

        catalogue = _load_catalogue(session)
        defn = catalogue.resolve_for_date(kpi_id, business_date)
        if defn is None:
            history = catalogue.history(kpi_id)
            if not history:
                return _error_response(
                    404,
                    "KPI_NOT_FOUND",
                    f"KPI '{raw_kpi}' is not defined in the governed KPI catalogue.",
                    {"kpi": raw_kpi},
                )
            defn = history[-1]

        canonical_region = region_rows[0].region
        region_stores = [
            _to_domain_store(r) for r in region_rows if r.opened_on <= business_date
        ]
        formats_in_region = sorted({s.format for s in region_stores})
        target_book = _load_target_book_for_months(
            session, formats_in_region, [business_date.strftime("%Y-%m")]
        )

        # Compute/load format-wide peers so F-05 format median & R-06 peer floor apply accurately
        all_format_rows = session.scalars(
            select(StoreORM).where(StoreORM.format.in_(formats_in_region))
        ).all()
        all_format_stores = [
            _to_domain_store(r) for r in all_format_rows if r.opened_on <= business_date
        ]

        values_by_store: Dict[str, Optional[KPIValue]] = {}
        for st in all_format_stores:
            day_kpis = _get_or_compute_store_day(
                session, st, business_date, catalogue, target_book, reference_clock
            )
            values_by_store[st.store_id] = next(
                (kv for kv in day_kpis if kv.kpi_id == kpi_id), None
            )

        format_medians: Dict[str, Optional[float]] = {}
        format_peer_counts: Dict[str, int] = {}
        for fmt in formats_in_region:
            peer_vals: List[float] = []
            for st in all_format_stores:
                if st.format == fmt:
                    kv = values_by_store.get(st.store_id)
                    if kv is not None and kv.value is not None:
                        peer_vals.append(kv.value)
            format_peer_counts[fmt] = len(peer_vals)
            if len(peer_vals) >= settings.MIN_FORMAT_STORES:
                format_medians[fmt] = float(median(peer_vals))
            else:
                format_medians[fmt] = None

        ranked_entries = []
        incomplete_entries = []

        for st in region_stores:
            kv = values_by_store.get(st.store_id)
            target = target_book.lookup(st.format, business_date, kpi_id)
            fmt_median = format_medians.get(st.format)
            peer_count = format_peer_counts.get(st.format, 0)

            fair_index: Optional[float] = None
            benchmark_note: Optional[str] = None
            if kv is not None and kv.value is not None:
                if fmt_median is not None and fmt_median != 0.0:
                    fair_index = round((kv.value / fmt_median) * 100.0, 2)
                else:
                    benchmark_note = (
                        f"R-06: Format '{st.format}' has {peer_count} reporting stores "
                        f"(minimum {settings.MIN_FORMAT_STORES} required for format median)."
                    )

            entry = {
                "store_id": st.store_id,
                "format": st.format,
                "region": st.region,
                "selling_area_sqft": st.selling_area_sqft,
                "kpi_id": kpi_id,
                "kpi_version": kv.kpi_version if kv else defn.version,
                "value": kv.value if kv else None,
                "target_value": target.target_value if target else None,
                "status": kv.status if kv else "INCOMPLETE",
                "format_median": round(fmt_median, 4) if fmt_median is not None else None,
                "fair_index": fair_index,
                "peer_count": peer_count,
                "benchmark_note": benchmark_note,
            }

            if entry["value"] is None:
                incomplete_entries.append(entry)
            else:
                ranked_entries.append(entry)

        ranked_entries.sort(
            key=lambda item: (item["value"], item["store_id"]),
            reverse=defn.higher_is_better,
        )
        incomplete_entries.sort(key=lambda item: item["store_id"])

        rankings = []
        for idx, item in enumerate(ranked_entries, start=1):
            rankings.append({"rank": idx, **item})
        for item in incomplete_entries:
            rankings.append({"rank": None, **item})

        return (
            jsonify(
                {
                    "region": canonical_region,
                    "business_date": business_date.isoformat(),
                    "kpi_id": kpi_id,
                    "requested_kpi": raw_kpi,
                    "name": defn.name,
                    "unit": defn.unit,
                    "higher_is_better": defn.higher_is_better,
                    "store_count": len(rankings),
                    "rankings": rankings,
                }
            ),
            200,
        )


def create_app(
    session_factory: Optional[Callable[[], Session]] = None,
    reference_clock: Optional[datetime] = None,
) -> Flask:
    app = Flask(__name__)
    app.config["SESSION_FACTORY"] = session_factory or SessionLocal
    app.config["REFERENCE_CLOCK"] = reference_clock
    app.register_blueprint(api_v1)
    return app