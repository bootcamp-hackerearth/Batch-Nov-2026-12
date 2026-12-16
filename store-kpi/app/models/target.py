from sqlalchemy import Column, String, Date, Numeric
from app.base import Base


class TargetModel(Base):
    __tablename__ = "target"

    format = Column(String(30), primary_key=True)
    month = Column(Date, primary_key=True)
    kpi_id = Column(String(50), primary_key=True)

    target_value = Column(Numeric(14, 4), nullable=False)