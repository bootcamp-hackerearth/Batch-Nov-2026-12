from getpass import getpass
from sqlalchemy import create_engine, URL
from kpi_definition_model import create_table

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
    create_table(engine)
    print("kpi_definition table created successfully!")
except Exception as error:
    print("Connection failed:", error)
finally:
    engine.dispose()