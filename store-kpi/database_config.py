from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import os

from app.base import Base
from app.models.kpi_definition import KPIDefinitionModel
from app.models.store import StoreModel
from app.models.store_daily_input import StoreDailyInputModel
from app.models.target import TargetModel
from app.models.kpi_value import KPIValueModel

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL, echo=True)

SessionLocal = sessionmaker(bind=engine)


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    print("Tables created successfully!")