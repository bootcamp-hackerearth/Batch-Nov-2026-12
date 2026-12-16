from getpass import getpass

from sqlalchemy import create_engine, URL
from sqlalchemy.orm import sessionmaker

from database.kpi_definition_model import Base
from database.store_models import StoreModel, StoreDailyInputModel
from database.kpi_value_model import KPIValueModel
from database.target_model import TargetModel


def create_database_session():
    password = getpass("Enter MySQL root password: ")

    connection_url = URL.create(
        drivername="mysql+pymysql",
        username="root",
        password=password,
        host="localhost",
        database="store_kpi"
    )

    engine = create_engine(connection_url)

    SessionLocal = sessionmaker(bind=engine)

    return engine, SessionLocal