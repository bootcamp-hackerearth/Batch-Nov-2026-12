
from sqlalchemy import Column, String, Integer, Date, Numeric, DateTime, ForeignKeyConstraint
from database.kpi_definition_model import Base


class KPIValueModel(Base):
    __tablename__ = "kpi_value"

    store_id = Column(String(50), primary_key=True)
    business_date = Column(Date, primary_key=True)
    kpi_id = Column(String(50), primary_key=True)
    kpi_version = Column(Integer, primary_key=True)
    value = Column(Numeric(14, 4), nullable=True)
    status = Column(String(30), nullable=False)
    computed_at = Column(DateTime, nullable=False)

    __table_args__ = (
        ForeignKeyConstraint(
            ["store_id", "business_date"],
            ["store_daily_input.store_id",
             "store_daily_input.business_date"]
        ),
        ForeignKeyConstraint(
            ["kpi_id", "kpi_version"],
            ["kpi_definition.kpi_id",
             "kpi_definition.version"]
        ),
    )
