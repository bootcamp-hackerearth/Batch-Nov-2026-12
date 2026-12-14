from sqlalchemy import Column, String, Integer, Boolean, Date
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class KPIDefinitionModel(Base):
    __tablename__ = "kpi_definition"

    kpi_id = Column(String(50), primary_key=True)
    version = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    formula = Column(String(255), nullable=False)
    unit = Column(String(30), nullable=False)
    higher_is_better = Column(Boolean, nullable=False)
    owner = Column(String(100), nullable=False)
    effective_from = Column(Date, nullable=False)

if __name__ == "__main__":
    print("Table name:", KPIDefinitionModel.__tablename__)
    print("Columns:", list(KPIDefinitionModel.__table__.columns.keys()))
    print("Primary key:", [
        column.name
        for column in KPIDefinitionModel.__table__.primary_key.columns
    ])

def create_table(engine):
    Base.metadata.create_all(engine)