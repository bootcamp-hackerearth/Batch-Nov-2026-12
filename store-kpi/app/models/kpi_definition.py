from sqlalchemy import Column, Integer, String, Text, Boolean, Date
from app.base import Base

class KPIDefinitionModel(Base):
    __tablename__ = "kpi_definition"

    kpi_id = Column(String(50), primary_key=True)
    version = Column(Integer, primary_key=True)
    name = Column(String(60))
    formula = Column(Text)
    numerator_source = Column(String(30))
    denominator_source = Column(String(30))
    unit = Column(String(30))
    higher_is_better = Column(Boolean)
    owner = Column(String(60))
    effective_from = Column(Date)

if __name__ == "__main__":
    print(KPIDefinitionModel.__tablename__)
    print(KPIDefinitionModel.__table__.columns.keys())