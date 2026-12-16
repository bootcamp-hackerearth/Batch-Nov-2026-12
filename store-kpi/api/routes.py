import os
from pathlib import Path
from dotenv import load_dotenv
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from db.models import Base
from datetime import date, datetime, timezone, timedelta
from statistics import median
from typing import Any, Callable, Dict, List, Optional, Tuple

from flask import Blueprint, Flask, current_app, jsonify, request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from catalogue import (
    CatalogueGovernanceError,
    KPICatalogue,
    KPIDefinition,
    RestatementAuditRecord,
    apply_formula_change_and_restate,
    create_standard_catalogue,
)
from comparison import build_fair_comparison_response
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
db = SQLAlchemy(model_class=Base)
migrate = Migrate()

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


def _has_admin_role(body: Optional[Dict[str, Any]] = None) -> bool:
    header_role = (request.headers.get("X-Role") or "").strip().lower()
    if header_role == "admin":
        return True
    if isinstance(body, dict):
        body_role = str(body.get("role", "")).strip().lower()
        if body_role == "admin":
            return True
    return False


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


def _to_domain_daily_input(row: StoreDailyInputORM) -> StoreDailyInput:
    return StoreDailyInput(
        store_id=row.store_id,
        business_date=row.business_date,
        net_sales=float(row.net_sales) if row.net_sales is not None else None,
        transactions=row.transactions,
        footfall=row.footfall,
        labour_cost=float(row.labour_cost) if row.labour_cost is not None else None,
        shrink_value=float(row.shrink_value) if row.shrink_value is not None else None,
        active_skus=row.active_skus,
        in_stock_skus=row.in_stock_skus,
        completeness_flags=dict(row.completeness_flags or {}),
    )


def _serialize_definition(defn: KPIDefinition) -> Dict[str, Any]:
    return {
        "kpi_id": defn.kpi_id,
        "version": defn.version,
        "name": defn.name,
        "formula": defn.formula,
        "numerator_source": defn.numerator_source,
        "denominator_source": defn.denominator_source,
        "unit": defn.unit,
        "higher_is_better": defn.higher_is_better,
        "owner": defn.owner,
        "effective_from": defn.effective_from.isoformat(),
        "effective_to": defn.effective_to.isoformat() if defn.effective_to else None,
    }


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
    daily_inputs = [_to_domain_daily_input(input_row)] if input_row is not None else []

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
                    "kpi_version": (
                        match.kpi_version
                        if match
                        else (defn.version if defn else None)
                    ),
                    "value": match.value if match else None,
                    "target_value": target.target_value if target else None,
                    "status": match.status if match else "INCOMPLETE",
                }
            )

        latest_defn = (
            catalogue.resolve_for_date(kpi_id, end_date)
            or catalogue.history(kpi_id)[-1]
        )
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
                "format_median": (
                    round(fmt_median, 4) if fmt_median is not None else None
                ),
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


@api_v1.get("/stores/<string:store_id>/comparison")
def get_store_fair_comparison(store_id: str):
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

        target_store = _to_domain_store(store_row)
        if not target_store.is_open_on(business_date):
            return _error_response(
                422,
                "STORE_NOT_OPEN",
                f"R-04: Store '{store_id}' had not opened yet on {business_date.isoformat()}.",
                {
                    "store_id": store_id,
                    "business_date": business_date.isoformat(),
                    "opened_on": target_store.opened_on.isoformat(),
                },
            )

        format_rows = session.scalars(
            select(StoreORM).where(StoreORM.format == target_store.format)
        ).all()
        format_stores = [
            _to_domain_store(r) for r in format_rows if r.opened_on <= business_date
        ]

        if len(format_stores) < settings.MIN_FORMAT_STORES:
            return _error_response(
                404,
                "INSUFFICIENT_FORMAT_PEERS",
                f"R-06: Format '{target_store.format}' has {len(format_stores)} store(s); "
                f"at least {settings.MIN_FORMAT_STORES} stores are required for fair comparison.",
                {
                    "store_id": store_id,
                    "format": target_store.format,
                    "peer_count": len(format_stores),
                    "required_peers": settings.MIN_FORMAT_STORES,
                },
            )

        catalogue = _load_catalogue(session)
        target_book = _load_target_book_for_months(
            session, [target_store.format], [business_date.strftime("%Y-%m")]
        )

        all_values: List[KPIValue] = []
        for st in format_stores:
            all_values.extend(
                _get_or_compute_store_day(
                    session, st, business_date, catalogue, target_book, reference_clock
                )
            )

        comparison = build_fair_comparison_response(
            kpi_values=all_values,
            stores=format_stores,
            store_format=target_store.format,
            target_date=business_date,
        )

        if not comparison.get("eligible", False):
            return _error_response(
                404,
                "INSUFFICIENT_FORMAT_PEERS",
                str(
                    comparison.get(
                        "reason",
                        f"R-06: Fewer than {settings.MIN_FORMAT_STORES} stores reported valid data.",
                    )
                ),
                {
                    "store_id": store_id,
                    "format": target_store.format,
                    "business_date": business_date.isoformat(),
                },
            )

        results = comparison.get("results", [])
        store_entry = next(
            (row for row in results if row["store_id"] == store_id), None
        )

        return (
            jsonify(
                {
                    "store_id": store_id,
                    "format": target_store.format,
                    "region": target_store.region,
                    "business_date": business_date.isoformat(),
                    "kpi_id": comparison.get("kpi_id", "SALES_PER_SQFT"),
                    "index_baseline": 100.0,
                    "store_comparison": store_entry,
                    "format_peers": results,
                }
            ),
            200,
        )


@api_v1.post("/admin/kpi-definitions")
def create_kpi_definition_version():
    session_factory: Callable[[], Session] = current_app.config.get(
        "SESSION_FACTORY", SessionLocal
    )
    reference_clock: Optional[datetime] = current_app.config.get("REFERENCE_CLOCK")

    body = request.get_json(silent=True)
    if current_app.config.get("ENFORCE_ADMIN_ROLE", False) and not _has_admin_role(body):
        return _error_response(
            403,
            "ADMIN_ROLE_REQUIRED",
            "Admin role is required to create or update governed KPI definitions.",
        )

    if not isinstance(body, dict):
        return _error_response(
            400,
            "INVALID_JSON_BODY",
            "Request body must be a valid JSON object.",
        )

    required_fields = ("kpi_id", "formula", "numerator_source", "owner", "effective_from")
    missing = [f for f in required_fields if not str(body.get(f, "")).strip()]
    if missing:
        return _error_response(
            400,
            "MISSING_REQUIRED_FIELDS",
            f"Missing required field(s): {', '.join(missing)}.",
            {"missing_fields": missing},
        )

    kpi_id = _normalize_kpi_id(str(body["kpi_id"]))
    formula = str(body["formula"]).strip()
    numerator_source = str(body["numerator_source"]).strip()
    raw_denom = body.get("denominator_source")
    denominator_source = (
        str(raw_denom).strip() if raw_denom is not None and str(raw_denom).strip() else None
    )
    owner = str(body["owner"]).strip()

    try:
        effective_from = date.fromisoformat(str(body["effective_from"]).strip())
    except ValueError:
        return _error_response(
            400,
            "INVALID_DATE_FORMAT",
            f"Invalid 'effective_from' date '{body['effective_from']}'. Expected YYYY-MM-DD.",
        )

    restate_existing = bool(body.get("restate_existing", True))

    with session_factory() as session:
        existing_orm_rows = session.scalars(
            select(KPIDefinitionORM)
            .where(KPIDefinitionORM.kpi_id == kpi_id)
            .order_by(KPIDefinitionORM.version.asc())
        ).all()

        if not existing_orm_rows:
            name = str(body.get("name", "")).strip()
            unit = str(body.get("unit", "")).strip()
            if not name or not unit:
                return _error_response(
                    400,
                    "MISSING_NEW_KPI_METADATA",
                    f"Creating initial v1 definition for '{kpi_id}' requires 'name' and 'unit'.",
                )
            higher_is_better = bool(body.get("higher_is_better", True))
            new_defn = KPIDefinition(
                kpi_id=kpi_id,
                name=name,
                formula=formula,
                numerator_source=numerator_source,
                denominator_source=denominator_source,
                unit=unit,
                owner=owner,
                version=1,
                effective_from=effective_from,
                higher_is_better=higher_is_better,
            )
            session.add(
                KPIDefinitionORM(
                    kpi_id=new_defn.kpi_id,
                    version=new_defn.version,
                    name=new_defn.name,
                    formula=new_defn.formula,
                    numerator_source=new_defn.numerator_source,
                    denominator_source=new_defn.denominator_source,
                    unit=new_defn.unit,
                    higher_is_better=new_defn.higher_is_better,
                    owner=new_defn.owner,
                    effective_from=new_defn.effective_from,
                    effective_to=new_defn.effective_to,
                )
            )
            session.commit()
            return (
                jsonify(
                    {
                        "definition": _serialize_definition(new_defn),
                        "prior_definition": None,
                        "restated_rows_appended": 0,
                    }
                ),
                201,
            )

        for row in existing_orm_rows:
            if effective_from <= row.effective_from:
                return _error_response(
                    409,
                    "EFFECTIVE_DATE_OVERLAP",
                    f"effective_from ({effective_from.isoformat()}) overlaps or precedes "
                    f"existing {kpi_id} v{row.version} (effective_from={row.effective_from.isoformat()}).",
                    {
                        "kpi_id": kpi_id,
                        "requested_effective_from": effective_from.isoformat(),
                        "conflicting_version": row.version,
                        "conflicting_effective_from": row.effective_from.isoformat(),
                        "conflicting_effective_to": (
                            row.effective_to.isoformat() if row.effective_to else None
                        ),
                    },
                )
            if row.effective_to is not None and effective_from <= row.effective_to:
                return _error_response(
                    409,
                    "EFFECTIVE_DATE_OVERLAP",
                    f"effective_from ({effective_from.isoformat()}) falls inside closed "
                    f"{kpi_id} v{row.version} window ({row.effective_from.isoformat()} to {row.effective_to.isoformat()}).",
                    {
                        "kpi_id": kpi_id,
                        "requested_effective_from": effective_from.isoformat(),
                        "conflicting_version": row.version,
                        "conflicting_effective_from": row.effective_from.isoformat(),
                        "conflicting_effective_to": row.effective_to.isoformat(),
                    },
                )

        catalogue = _load_catalogue(session)
        unit_override = str(body["unit"]).strip() if body.get("unit") else None
        hib_override = (
            bool(body["higher_is_better"])
            if "higher_is_better" in body and body["higher_is_better"] is not None
            else None
        )

        affected_value_rows = session.scalars(
            select(KPIValueORM).where(
                KPIValueORM.kpi_id == kpi_id,
                KPIValueORM.business_date >= effective_from,
            )
        ).all()

        try:
            if restate_existing and affected_value_rows:
                affected_dates = sorted({r.business_date for r in affected_value_rows})
                all_stores = [_to_domain_store(s) for s in session.scalars(select(StoreORM)).all()]
                input_rows = session.scalars(
                    select(StoreDailyInputORM).where(
                        StoreDailyInputORM.business_date.in_(affected_dates)
                    )
                ).all()
                daily_inputs = [_to_domain_daily_input(r) for r in input_rows]
                prior_values = [
                    KPIValue(
                        store_id=r.store_id,
                        business_date=r.business_date,
                        kpi_id=r.kpi_id,
                        kpi_version=r.kpi_version,
                        value=float(r.value) if r.value is not None else None,
                        status=r.status,
                        computed_at=r.computed_at,
                    )
                    for r in affected_value_rows
                ]
                formats = sorted({s.format for s in all_stores})
                months = sorted({d.strftime("%Y-%m") for d in affected_dates})
                target_book = _load_target_book_for_months(session, formats, months)

                outcome = apply_formula_change_and_restate(
                    catalogue=catalogue,
                    kpi_id=kpi_id,
                    new_formula=formula,
                    numerator_source=numerator_source,
                    denominator_source=denominator_source,
                    effective_from=effective_from,
                    owner=owner,
                    stores=all_stores,
                    daily_inputs=daily_inputs,
                    prior_values=prior_values,
                    target_book=target_book,
                    unit=unit_override,
                    higher_is_better=hib_override,
                    reference_clock=reference_clock,
                )
                prior_defn = outcome.prior_definition
                new_defn = outcome.new_definition

                existing_keys = {
                    (r.store_id, r.business_date, r.kpi_id, r.kpi_version)
                    for r in affected_value_rows
                }
                new_kv_rows = [
                    kv
                    for kv in outcome.all_version_rows
                    if (kv.store_id, kv.business_date, kv.kpi_id, kv.kpi_version)
                    not in existing_keys
                ]
                for kv in new_kv_rows:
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
                restated_count = len(new_kv_rows)
            else:
                new_defn = catalogue.supersede(
                    kpi_id=kpi_id,
                    formula=formula,
                    numerator_source=numerator_source,
                    denominator_source=denominator_source,
                    effective_from=effective_from,
                    owner=owner,
                    unit=unit_override,
                    higher_is_better=hib_override,
                )
                prior_defn = catalogue.history(kpi_id)[-2]
                restated_count = 0
        except (CatalogueGovernanceError, ValueError) as exc:
            return _error_response(
                409,
                "EFFECTIVE_DATE_OVERLAP",
                str(exc),
                {"kpi_id": kpi_id, "effective_from": effective_from.isoformat()},
            )

        prior_orm = session.get(KPIDefinitionORM, (prior_defn.kpi_id, prior_defn.version))
        if prior_orm is not None:
            prior_orm.effective_to = prior_defn.effective_to

        session.add(
            KPIDefinitionORM(
                kpi_id=new_defn.kpi_id,
                version=new_defn.version,
                name=new_defn.name,
                formula=new_defn.formula,
                numerator_source=new_defn.numerator_source,
                denominator_source=new_defn.denominator_source,
                unit=new_defn.unit,
                higher_is_better=new_defn.higher_is_better,
                owner=new_defn.owner,
                effective_from=new_defn.effective_from,
                effective_to=new_defn.effective_to,
            )
        )
        session.commit()

        return (
            jsonify(
                {
                    "definition": _serialize_definition(new_defn),
                    "prior_definition": _serialize_definition(prior_defn),
                    "restated_rows_appended": restated_count,
                }
            ),
            201,
        )


@api_v1.post("/admin/restatements")
def create_kpi_restatement():
    session_factory: Callable[[], Session] = current_app.config.get(
        "SESSION_FACTORY", SessionLocal
    )
    reference_clock: Optional[datetime] = current_app.config.get("REFERENCE_CLOCK")

    body = request.get_json(silent=True)
    if not _has_admin_role(body):
        return _error_response(
            403,
            "ADMIN_ROLE_REQUIRED",
            "Admin role ('X-Role: admin') is required to trigger KPI restatements.",
        )

    if not isinstance(body, dict):
        return _error_response(
            400,
            "INVALID_JSON_BODY",
            "Request body must be a valid JSON object.",
        )

    required_fields = ("kpi_id", "start_date", "end_date")
    missing = [f for f in required_fields if not str(body.get(f, "")).strip()]
    if missing:
        return _error_response(
            400,
            "MISSING_REQUIRED_FIELDS",
            f"Missing required field(s): {', '.join(missing)}.",
            {"missing_fields": missing},
        )

    kpi_id = _normalize_kpi_id(str(body["kpi_id"]))
    reason = str(body.get("reason", "Approved administrative restatement")).strip()

    try:
        start_date = date.fromisoformat(str(body["start_date"]).strip())
        end_date = date.fromisoformat(str(body["end_date"]).strip())
    except ValueError:
        return _error_response(
            400,
            "INVALID_DATE_FORMAT",
            "Both 'start_date' and 'end_date' must be valid ISO dates (YYYY-MM-DD).",
        )

    if start_date > end_date:
        return _error_response(
            400,
            "INVALID_DATE_RANGE",
            f"start_date ({start_date.isoformat()}) cannot be after end_date ({end_date.isoformat()}).",
        )

    raw_version = body.get("kpi_version") or body.get("version")
    requested_version: Optional[int] = None
    if raw_version is not None:
        try:
            requested_version = int(raw_version)
            if requested_version < 1:
                raise ValueError("version < 1")
        except (TypeError, ValueError):
            return _error_response(
                400,
                "INVALID_KPI_VERSION",
                f"Invalid 'kpi_version' '{raw_version}'. Must be a positive integer.",
            )

    try:
        assert_completed_business_day(end_date, reference_clock=reference_clock)
    except ValueError as exc:
        return _error_response(
            422,
            "UNPROCESSABLE_BUSINESS_DATE",
            str(exc),
            {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
        )

    with session_factory() as session:
        catalogue = _load_catalogue(session)
        versions = catalogue.history(kpi_id)
        if not versions:
            return _error_response(
                404,
                "KPI_NOT_FOUND",
                f"KPI '{body['kpi_id']}' is not defined in the governed KPI catalogue.",
                {"kpi_id": kpi_id},
            )

        target_defn: Optional[KPIDefinition] = None
        if requested_version is not None:
            target_defn = next(
                (v for v in versions if v.version == requested_version), None
            )
            if target_defn is None:
                return _error_response(
                    404,
                    "KPI_VERSION_NOT_FOUND",
                    f"Version {requested_version} does not exist for KPI '{kpi_id}'.",
                    {"kpi_id": kpi_id, "kpi_version": requested_version},
                )
        else:
            target_defn = versions[-1]

        all_stores = [_to_domain_store(s) for s in session.scalars(select(StoreORM)).all()]
        if not all_stores:
            return _error_response(
                404,
                "NO_STORES_FOUND",
                "No stores exist in the store master table to restate.",
            )

        num_days = (end_date - start_date).days + 1
        date_window = [start_date + timedelta(days=i) for i in range(num_days)]

        input_rows = session.scalars(
            select(StoreDailyInputORM).where(
                StoreDailyInputORM.business_date >= start_date,
                StoreDailyInputORM.business_date <= end_date,
            )
        ).all()
        daily_inputs = [_to_domain_daily_input(r) for r in input_rows]

        prior_orm_rows = session.scalars(
            select(KPIValueORM).where(
                KPIValueORM.kpi_id == kpi_id,
                KPIValueORM.business_date >= start_date,
                KPIValueORM.business_date <= end_date,
            )
        ).all()

        existing_keys = {
            (r.store_id, r.business_date, r.kpi_id, r.kpi_version)
            for r in prior_orm_rows
        }
        latest_prior_by_store_day: Dict[Tuple[str, date], KPIValueORM] = {}
        for r in prior_orm_rows:
            key = (r.store_id, r.business_date)
            prev = latest_prior_by_store_day.get(key)
            if prev is None or r.kpi_version > prev.kpi_version:
                latest_prior_by_store_day[key] = r

        formats = sorted({s.format for s in all_stores})
        months = sorted({d.strftime("%Y-%m") for d in date_window})
        target_book = _load_target_book_for_months(session, formats, months)

        # Build a single-version catalogue pinned to the requested version for deterministic restatement
        pinned_defn = KPIDefinition(
            kpi_id=target_defn.kpi_id,
            name=target_defn.name,
            formula=target_defn.formula,
            numerator_source=target_defn.numerator_source,
            denominator_source=target_defn.denominator_source,
            unit=target_defn.unit,
            owner=target_defn.owner,
            version=target_defn.version,
            effective_from=start_date,
            higher_is_better=target_defn.higher_is_better,
            effective_to=end_date,
        )
        pinned_catalogue = KPICatalogue([pinned_defn])

        ts = datetime.now(timezone.utc)
        appended_rows: List[KPIValue] = []
        audit_records: List[RestatementAuditRecord] = []

        for day in date_window:
            open_stores = [s for s in all_stores if s.is_open_on(day)]
            if not open_stores:
                continue

            raw_kpis = run_kpi_computation(
                business_date=day,
                stores=open_stores,
                daily_inputs=daily_inputs,
                catalogue=pinned_catalogue,
                timestamp=ts,
                reference_clock=reference_clock,
            )
            scored_kpis = apply_targets(
                raw_kpis, open_stores, target_book, pinned_catalogue
            )

            for fresh in scored_kpis:
                key_4 = (
                    fresh.store_id,
                    fresh.business_date,
                    fresh.kpi_id,
                    fresh.kpi_version,
                )
                if key_4 not in existing_keys:
                    session.add(
                        KPIValueORM(
                            store_id=fresh.store_id,
                            business_date=fresh.business_date,
                            kpi_id=fresh.kpi_id,
                            kpi_version=fresh.kpi_version,
                            value=fresh.value,
                            status=fresh.status,
                            computed_at=fresh.computed_at,
                        )
                    )
                    existing_keys.add(key_4)
                    appended_rows.append(fresh)

                old_orm = latest_prior_by_store_day.get((fresh.store_id, day))
                old_val = (
                    float(old_orm.value)
                    if old_orm is not None and old_orm.value is not None
                    else None
                )
                old_ver = old_orm.kpi_version if old_orm is not None else 0
                old_status = old_orm.status if old_orm is not None else "NONE"

                if (
                    old_orm is None
                    or old_ver != fresh.kpi_version
                    or old_val != fresh.value
                    or old_status != fresh.status
                ):
                    audit_records.append(
                        RestatementAuditRecord(
                            store_id=fresh.store_id,
                            business_date=day,
                            kpi_id=kpi_id,
                            previous_version=old_ver,
                            restated_version=fresh.kpi_version,
                            previous_value=old_val,
                            restated_value=fresh.value,
                            previous_status=old_status,
                            restated_status=fresh.status,
                            reason=reason,
                            recorded_at=ts,
                        )
                    )

        session.commit()

        return (
            jsonify(
                {
                    "kpi_id": kpi_id,
                    "restated_version": target_defn.version,
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                    "reason": reason,
                    "appended_rows_count": len(appended_rows),
                    "audit_count": len(audit_records),
                    "audit_trail": [
                        {
                            "store_id": rec.store_id,
                            "business_date": rec.business_date.isoformat(),
                            "kpi_id": rec.kpi_id,
                            "previous_version": rec.previous_version,
                            "restated_version": rec.restated_version,
                            "previous_value": rec.previous_value,
                            "restated_value": rec.restated_value,
                            "previous_status": rec.previous_status,
                            "restated_status": rec.restated_status,
                            "reason": rec.reason,
                            "recorded_at": rec.recorded_at.isoformat(),
                        }
                        for rec in audit_records
                    ],
                }
            ),
            201,
        )


def create_app(
    session_factory: Optional[Callable[[], Session]] = None,
    reference_clock: Optional[datetime] = None,
) -> Flask:
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")

    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-insecure-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://root:password@localhost:3306/store_kpi",
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SESSION_FACTORY"] = session_factory or SessionLocal
    app.config["REFERENCE_CLOCK"] = reference_clock

    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(api_v1)
    return app