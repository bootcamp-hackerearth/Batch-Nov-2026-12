
from database.base import Base
from database.connection import engine

# Import all models so SQLAlchemy registers their tables
from database.db_models import (
    KPIDefinitionModel,
    StoreModel,
    StoreDailyInputModel,
    KPIValueModel,
    TargetModel
)


def create_tables():

    Base.metadata.create_all(bind=engine)

    print("All database tables created successfully!")


if __name__ == "__main__":
    create_tables()
