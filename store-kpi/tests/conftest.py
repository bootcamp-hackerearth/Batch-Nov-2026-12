import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import create_app
from app.base import Base

from app.models.store import StoreModel
from app.models.kpi_definition import KPIDefinitionModel
from app.models.store_daily_input import StoreDailyInputModel
from app.models.kpi_value import KPIValueModel
from app.models.target import TargetModel

from app.api.routes import stores as stores_routes
from app.api.routes import admin as admin_routes


@pytest.fixture
def test_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True
    )

    connection = engine.connect()
    transaction = connection.begin()

    TestSessionLocal = sessionmaker(
        bind=connection,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True
    )

    Base.metadata.create_all(bind=connection)

    try:
        yield TestSessionLocal

    finally:
        transaction.rollback()
        connection.close()
        engine.dispose()


@pytest.fixture
def test_client(test_db, monkeypatch):

    monkeypatch.setattr(stores_routes, "SessionLocal", test_db)

    monkeypatch.setattr(admin_routes, "SessionLocal", test_db)

    app = create_app()

    with app.test_client() as client:
        yield client
