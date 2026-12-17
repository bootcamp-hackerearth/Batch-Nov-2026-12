from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class TargetModel(Base):
    __tablename__ = "target"
    __table_args__ = (
        UniqueConstraint(
            "store_id",
            "kpi_id",
            "period_start",
            "period_end",
            name="uq_target_store_kpi_period",
        ),
        CheckConstraint("period_end >= period_start", name="chk_target_period_valid"),
        Index("idx_target_kpi_period", "kpi_id", "period_start", "period_end"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    store_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("store.store_id"), nullable=False
    )
    kpi_id: Mapped[str] = mapped_column(String(64), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    target_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    def __repr__(self) -> str:
        return (
            f"<TargetModel(store_id={self.store_id!r}, kpi_id={self.kpi_id!r}, "
            f"period_start={self.period_start!r}, period_end={self.period_end!r})>"
        )