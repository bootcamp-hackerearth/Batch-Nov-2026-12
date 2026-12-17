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


class KpiValueModel(Base):
    __tablename__ = "kpi_value"
    __table_args__ = (
        UniqueConstraint(
            "store_id",
            "kpi_id",
            "version",
            "business_date",
            name="uq_kpi_value_store_kpi_ver_date",
        ),
        CheckConstraint("version > 0", name="chk_kpi_value_version_positive"),
        Index("idx_kpi_value_date_kpi", "business_date", "kpi_id"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    store_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("store.store_id"), nullable=False
    )
    kpi_id: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    def __repr__(self) -> str:
        return (
            f"<KpiValueModel(store_id={self.store_id!r}, kpi_id={self.kpi_id!r}, "
            f"version={self.version}, business_date={self.business_date!r})>"
        )