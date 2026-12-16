from sqlalchemy import Column, Integer, String, Text, Boolean, Date
from app.base import Base

class KPIDefinitionModel(Base):
    __tablename__ = "kpi_definition"

    kpi_id = Column(String(50), primary_key=True)
    version = Column(Integer, primary_key=True)
    name = Column(Text)
    formula = Column(Text)
    numerator_source = Column(Text)
    denominator_source = Column(Text)
    unit = Column(Text)
    higher_is_better = Column(Boolean)
    owner = Column(Text)
    effective_from = Column(Date)

if __name__ == "__main__":
    print(KPIDefinitionModel.__tablename__)
    print(KPIDefinitionModel.__table__.columns.keys())