from sqlalchemy import (
    Column, String, Integer, Date, Numeric, DateTime,
    ForeignKey, ForeignKeyConstraint, CheckConstraint
)
from app.base import Base


class KPIValueModel(Base):
    __tablename__ = "kpi_value"

    store_id = Column(String(20), ForeignKey("store.store_id"), primary_key=True)
    business_date = Column(Date, primary_key=True)
    kpi_id = Column(String(50), primary_key=True)
    kpi_version = Column(Integer, primary_key=True)

    value = Column(Numeric(14, 4), nullable=True)
    status = Column(String(20), nullable=False)
    computed_at = Column(DateTime, nullable=False)

    __table_args__ = (
        ForeignKeyConstraint(
            ["kpi_id", "kpi_version"],
            ["kpi_definition.kpi_id", "kpi_definition.version"]
        ),
        CheckConstraint(
            "status IN ('on_track', 'watch', 'off_track', 'missing')"
        ),
    )
