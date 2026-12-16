from getpass import getpass
from sqlalchemy import create_engine, URL
from database.store_models import StoreModel, StoreDailyInputModel
from database.kpi_definition_model import Base
from database.kpi_value_model import KPIValueModel
from database.target_model import TargetModel

password = getpass("Enter MySQL root password: ")

connection_url = URL.create(
    drivername="mysql+pymysql",
    username="root",
    password=password,
    host="localhost",
    database="store_kpi"
)

engine = create_engine(connection_url)

try:
    with engine.connect() as connection:
        print("Successfully connected to store_kpi!")
    Base.metadata.create_all(engine)
    print("All database tables checked/created successfully!")
except Exception as error:
    print("Connection failed:", error)
finally:
    engine.dispose()