
import os
import sys
from datetime import date, datetime
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[1]

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from api import create_app
from database.base import Base
from database.db_models import (
    StoreModel,
    StoreDailyInputModel,
    KPIDefinitionModel,
    KPIValueModel,
    TargetModel,
)

load_dotenv(ROOT_DIR / ".env")


BUSINESS_DATE = date(2026, 3, 15)
STORE_ID = "TEST_T05_T06"
KPI_ID = "TEST_RESTATED_KPI"


@pytest.fixture
def t05_t06_environment():

    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is not set in .env")

    engine = create_engine(
        database_url,
        future=True,
        pool_pre_ping=True,
    )

    Base.metadata.create_all(engine)

    connection = engine.connect()
    transaction = connection.begin()

    TestSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
        future=True,
    )

    try:

        with TestSessionLocal() as session:

            # 1. Create test store

            session.merge(
                StoreModel(
                    store_id=STORE_ID,
                    format="Express",
                    selling_area_sqft=1800,
                    region="Kerala",
                    opened_on=date(2024, 1, 1),
                )
            )

            session.flush()

            # 2. Create daily input

            session.merge(
                StoreDailyInputModel(
                    store_id=STORE_ID,
                    business_date=BUSINESS_DATE,
                    net_sales=50000,
                    transactions=40,
                    footfall=100,
                    labour_cost=8000,
                    shrink_value=500,
                    active_skus=80,
                    in_stock_skus=75,
                    completeness_flags={
                        "pos": True,
                        "footfall": True,
                        "labour": True,
                        "stock": True,
                    },
                )
            )

            session.flush()
            session.commit()

        # 3. Create Flask application with test session factory

        app = create_app(
            "testing",
            session_factory=TestSessionLocal,
        )

        app.config["TESTING"] = True

        with app.test_client() as client:
            yield client, TestSessionLocal

    finally:
        transaction.rollback()
        connection.close()
        engine.dispose()


def create_kpi_definition(
    session,
    version=1,
    numerator_source="transactions",
    denominator_source="footfall",
    effective_from=date(2025, 1, 1),
):

    session.add(
        KPIDefinitionModel(
            kpi_id=KPI_ID,
            version=version,
            name="Test KPI",
            formula=f"{numerator_source} / {denominator_source}",
            numerator_source=numerator_source,
            denominator_source=denominator_source,
            unit="ratio",
            higher_is_better=True,
            owner="Operations",
            effective_from=effective_from,
        )
    )

    session.flush()


# ==========================================
# T05 - MISSING INPUT COMPLETENESS
# ==========================================

def test_t05_missing_input_returns_missing_status(
    t05_t06_environment,
):

    client, TestSessionLocal = t05_t06_environment

    # 1. Create KPI definition

    with TestSessionLocal() as session:

        create_kpi_definition(session)

        # Mark POS data as incomplete.
        # The transactions value exists, but its source is incomplete.

        raw_input = session.get(
            StoreDailyInputModel,
            (STORE_ID, BUSINESS_DATE),
        )

        raw_input.completeness_flags = {
            "pos": False,
            "footfall": True,
            "labour": True,
            "stock": True,
        }

        session.commit()

    # 2. Request KPI restatement

    response = client.post(
        "/api/v1/admin/restatements",
        json={
            "kpi_id": KPI_ID,
            "from": BUSINESS_DATE.isoformat(),
            "to": BUSINESS_DATE.isoformat(),
        },
        headers={
            "X-User-Role": "admin",
        },
    )

    assert response.status_code == 202

    payload = response.get_json()

    assert payload["kpi_id"] == KPI_ID
    assert payload["records_recomputed"] == 1

    # 3. Verify stored KPI result

    with TestSessionLocal() as session:

        result = session.get(
            KPIValueModel,
            (
                STORE_ID,
                BUSINESS_DATE,
                KPI_ID,
                1,
            ),
        )

        assert result is not None
        assert result.value is None
        assert result.status == "missing"


# ==========================================
# T06 - KPI RESTATEMENT
# ==========================================

def test_t06_restatement_creates_new_version_and_preserves_old(
    t05_t06_environment,
):

    client, TestSessionLocal = t05_t06_environment

    # 1. Create original KPI version

    with TestSessionLocal() as session:

        create_kpi_definition(
            session,
            version=1,
            numerator_source="transactions",
            denominator_source="footfall",
            effective_from=date(2025, 1, 1),
        )

        # Original KPI value:
        # 40 transactions / 100 footfall = 0.4

        session.add(
            TargetModel(
                format="Express",
                month=date(2026, 3, 1),
                kpi_id=KPI_ID,
                target_value=0.5,
            )
        )

        session.add(
            KPIValueModel(
                store_id=STORE_ID,
                business_date=BUSINESS_DATE,
                kpi_id=KPI_ID,
                kpi_version=1,
                value=0.4,
                status="WATCH",
                computed_at=datetime(2026, 3, 16, 4, 0),
            )
        )

        session.commit()

    # 2. Create new KPI version through API

    # New formula:
    # transactions / active_skus
    # 40 / 80 = 0.5

    response = client.post(
        "/api/v1/admin/kpi-definitions",
        json={
            "kpi_id": KPI_ID,
            "formula": "transactions / active_skus",
            "numerator_source": "transactions",
            "denominator_source": "active_skus",
            "effective_from": "2026-04-01",
            "owner": "Operations",
        },
    )

    assert response.status_code == 201

    payload = response.get_json()

    assert payload["kpi_id"] == KPI_ID
    assert payload["version"] == 2

    # 3. Verify admin authorization

    unauthorized_response = client.post(
        "/api/v1/admin/restatements",
        json={
            "kpi_id": KPI_ID,
            "from": BUSINESS_DATE.isoformat(),
            "to": BUSINESS_DATE.isoformat(),
        },
    )

    assert unauthorized_response.status_code == 403

    # 4. Restate historical business date using latest KPI version

    response = client.post(
        "/api/v1/admin/restatements",
        json={
            "kpi_id": KPI_ID,
            "from": BUSINESS_DATE.isoformat(),
            "to": BUSINESS_DATE.isoformat(),
        },
        headers={
            "X-User-Role": "admin",
        },
    )

    assert response.status_code == 202

    payload = response.get_json()

    assert payload["kpi_id"] == KPI_ID
    assert payload["records_recomputed"] == 1
    assert payload["job_id"]

    # 5. Verify both old and new KPI rows

    with TestSessionLocal() as session:

        results = session.scalars(
            select(KPIValueModel).where(
                KPIValueModel.store_id == STORE_ID,
                KPIValueModel.business_date == BUSINESS_DATE,
                KPIValueModel.kpi_id == KPI_ID,
            ).order_by(
                KPIValueModel.kpi_version
            )
        ).all()

        assert len(results) == 2

        old_result = next(
            item for item in results
            if item.kpi_version == 1
        )

        new_result = next(
            item for item in results
            if item.kpi_version == 2
        )

        # Old version must remain unchanged

        assert float(old_result.value) == pytest.approx(0.4)
        assert old_result.status == "WATCH"

        # New version must contain the recomputed value

        assert float(new_result.value) == pytest.approx(0.5)
        assert new_result.status == "ON_TRACK"
