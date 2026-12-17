from datetime import date, timedelta
from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import and_, create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import db.models  # noqa: F401
from api.routes.admin import router as admin_router
from api.routes.stores import get_db
from db.base import Base
from db.models.kpi_definition import KpiDefinitionModel
from db.models.kpi_value import KpiValueModel
from db.models.store import StoreModel


def make_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    app = FastAPI()
    app.include_router(admin_router)

    def override_get_db():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), SessionLocal


def seed_restatement_data(session):
    d1 = date.today() - timedelta(days=3)
    d2 = date.today() - timedelta(days=2)
    d3 = date.today() - timedelta(days=1)

    session.add(
        StoreModel(
            store_id="STR-001",
            name="Express One",
            format="express",
            region="south",
            area_sqft=Decimal("2000.00"),
            is_active=True,
        )
    )
    session.add_all(
        [
            KpiDefinitionModel(
                kpi_id="in_stock_rate",
                version=1,
                name="In Stock Rate",
                formula_text="in_stock_skus / total_skus",
                unit="ratio",
                higher_is_better=True,
                owner="analytics",
                effective_from=date(2025, 1, 1),
            ),
            KpiDefinitionModel(
                kpi_id="in_stock_rate",
                version=2,
                name="In Stock Rate v2",
                formula_text="adjusted_in_stock_skus / total_skus",
                unit="ratio",
                higher_is_better=True,
                owner="analytics",
                effective_from=date(2026, 1, 1),
            ),
        ]
    )
    session.add_all(
        [
            KpiValueModel(
                store_id="STR-001",
                kpi_id="in_stock_rate",
                version=1,
                business_date=d1,
                value=Decimal("0.700000"),
                status="BELOW_TARGET",
            ),
            KpiValueModel(
                store_id="STR-001",
                kpi_id="in_stock_rate",
                version=1,
                business_date=d2,
                value=Decimal("0.750000"),
                status="BELOW_TARGET",
            ),
            KpiValueModel(
                store_id="STR-001",
                kpi_id="in_stock_rate",
                version=1,
                business_date=d3,
                value=Decimal("0.800000"),
                status="ON_TARGET",
            ),
        ]
    )
    session.commit()
    return d1, d2, d3


def test_restatement_403_without_admin_role():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        d1, d2, _ = seed_restatement_data(session)

    # Missing X-Role header
    resp_no_role = client.post(
        "/api/v1/admin/restatements",
        json={
            "kpi_id": "in_stock_rate",
            "start_date": d1.isoformat(),
            "end_date": d2.isoformat(),
            "new_version": 2,
            "store_id": "STR-001",
        },
    )
    assert resp_no_role.status_code == 403

    # Non-admin role
    resp_viewer = client.post(
        "/api/v1/admin/restatements",
        headers={"X-Role": "viewer"},
        json={
            "kpi_id": "in_stock_rate",
            "start_date": d1.isoformat(),
            "end_date": d2.isoformat(),
            "new_version": 2,
            "store_id": "STR-001",
        },
    )
    assert resp_viewer.status_code == 403


def test_restatement_201_recomputes_range_with_new_version():
    client, SessionLocal = make_client()
    with SessionLocal() as session:
        d1, d2, d3 = seed_restatement_data(session)

    resp = client.post(
        "/api/v1/admin/restatements",
        headers={"X-Role": "admin"},
        json={
            "kpi_id": "in_stock_rate",
            "start_date": d1.isoformat(),
            "end_date": d2.isoformat(),
            "new_version": 2,
            "store_id": "STR-001",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["new_version"] == 2
    assert body["recomputed_count"] == 2

    with SessionLocal() as session:
        v2_rows = session.scalars(
            select(KpiValueModel).where(
                and_(
                    KpiValueModel.store_id == "STR-001",
                    KpiValueModel.kpi_id == "in_stock_rate",
                    KpiValueModel.version == 2,
                )
            )
        ).all()
        assert {r.business_date for r in v2_rows} == {d1, d2}

        # d3 should not have a v2 row
        v2_d3 = session.scalar(
            select(KpiValueModel).where(
                and_(
                    KpiValueModel.store_id == "STR-001",
                    KpiValueModel.kpi_id == "in_stock_rate",
                    KpiValueModel.version == 2,
                    KpiValueModel.business_date == d3,
                )
            )
        )
        assert v2_d3 is None