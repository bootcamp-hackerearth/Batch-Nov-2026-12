import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from api import create_app
from db.models import (
    Base,
    KPIDefinitionORM,
    KPIValueORM,
    StoreDailyInputORM,
    StoreORM,
    TargetORM,
)
from metrics.compute import evaluate_kpi
from metrics.compute import KPIDefinition, Store, StoreDailyInput

load_dotenv(ROOT_DIR / ".env")


@pytest.fixture
def t05_t06_client():
    """Flask test client backed by MySQL (DATABASE_URL from .env) with rollback."""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set in .env")

    engine = create_engine(database_url, future=True)
    Base.metadata.create_all(engine)

    connection = engine.connect()
    transaction = connection.begin()
    TestSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True,
    )

    with TestSessionLocal() as session:
        session.merge(
            StoreORM(
                store_id="TEST_T05",
                format="Express",
                selling_area_sqft=1800.0,
                region="Kerala",
                opened_on=date(2024, 1, 1),
            )
        )
        session.merge(
            KPIDefinitionORM(
                kpi_id="KPI001",
                version=1,
                name="conversion_rate",
                formula="transactions / footfall",
                numerator_source="transactions",
                denominator_source="footfall",
                unit="ratio",
                higher_is_better=True,
                owner="Store Operations",
                effective_from=date(2026, 1, 1),
            )
        )
        session.flush()

    fixed_clock = datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)
    app = create_app(session_factory=TestSessionLocal, reference_clock=fixed_clock)
    app.config["TESTING"] = True

    try:
        with app.test_client() as client:
            yield client, TestSessionLocal
    finally:
        transaction.rollback()
        connection.close()
        engine.dispose()


def test_t05_missing_data():
    """T-05: Missing denominator (footfall=None) returns value=None and status='INCOMPLETE'."""
    business_date = date(2026, 12, 17)
    fixed_clock = datetime(2026, 12, 18, 4, 0, tzinfo=timezone.utc)

    store = Store(
        store_id="TEST_T05",
        format="Express",
        selling_area_sqft=1800.0,
        region="Kerala",
        opened_on=date(2024, 1, 1),
    )

    definition = KPIDefinition(
        kpi_id="KPI001",
        version=1,
        name="conversion_rate",
        formula="transactions / footfall",
        numerator_source="transactions",
        denominator_source="footfall",
        unit="ratio",
        higher_is_better=True,
        owner="Store Operations",
        effective_from=date(2026, 1, 1),
    )

    daily_input = StoreDailyInput(
        store_id="TEST_T05",
        business_date=business_date,
        net_sales=100000.0,
        transactions=100,
        footfall=None,
        labour_cost=25000.0,
        shrink_value=500.0,
        active_skus=1000,
        in_stock_skus=950,
        completeness_flags={
            "net_sales": "OK",
            "transactions": "OK",
            "footfall": "MISSING",
            "labour": "OK",
            "stock": "OK",
        },
    )

    result = evaluate_kpi(
        definition=definition,
        store=store,
        business_date=business_date,
        daily_input=daily_input,
        timestamp=fixed_clock,
        reference_clock=fixed_clock,
    )

    assert result.value is None
    assert result.status == "INCOMPLETE"


def test_t06_restatement_keeps_history(t05_t06_client):
    """T-06: Creating v2 and restating preserves both v1 and v2 KPI values."""
    client, TestSessionLocal = t05_t06_client
    business_date = date(2026, 3, 15)

    with TestSessionLocal() as session:
        session.merge(
            StoreDailyInputORM(
                store_id="TEST_T05",
                business_date=business_date,
                transactions=40,
                footfall=100,
                active_skus=80,
                completeness_flags={
                    "transactions": True,
                    "footfall": True,
                    "stock": True,
                },
            )
        )
        session.merge(
            TargetORM(
                format="Express",
                month="2026-03",
                kpi_id="KPI001",
                target_value=0.5,
            )
        )
        session.merge(
            KPIValueORM(
                store_id="TEST_T05",
                business_date=business_date,
                kpi_id="KPI001",
                kpi_version=1,
                value=0.4,
                status="OFF_TRACK",
                computed_at=datetime.now(timezone.utc),
            )
        )
        session.flush()

    response = client.post(
        "/api/v1/admin/kpi-definitions",
        json={
            "kpi_id": "KPI001",
            "name": "Conversion Rate",
            "formula": "transactions / active_skus",
            "numerator_source": "transactions",
            "denominator_source": "active_skus",
            "unit": "ratio",
            "higher_is_better": True,
            "owner": "Operations",
            "effective_from": "2026-04-01",
        },
    )
    assert response.status_code == 201

    response = client.post(
        "/api/v1/admin/restatements",
        headers={"X-Role": "admin"},
        json={
            "kpi_id": "KPI001",
            "version": 2,
            "start_date": "2026-03-15",
            "end_date": "2026-03-15",
        },
    )
   
    assert response.status_code == 201

    with TestSessionLocal() as session:
        v1 = session.get(KPIValueORM, ("TEST_T05", business_date, "KPI001", 1))
        v2 = session.get(KPIValueORM, ("TEST_T05", business_date, "KPI001", 2))

        assert float(v1.value) == 0.4
        assert float(v2.value) == 0.5