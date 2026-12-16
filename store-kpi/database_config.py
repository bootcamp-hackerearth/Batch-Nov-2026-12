from sqlalchemy import create_engine
from dotenv import load_dotenv
import os

from app.base import Base
from app.models.kpi_definition import KPIDefinitionModel

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL, echo=True)


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    print("Tables created successfully!")