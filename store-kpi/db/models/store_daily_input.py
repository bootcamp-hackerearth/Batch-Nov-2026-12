from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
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


class StoreDailyInputModel(Base):
    __tablename__ = "store_daily_input"
    __table_args__ = (
        UniqueConstraint("store_id", "business_date", name="uq_store_daily_input_store_date"),
        CheckConstraint(
            "net_sales >= 0 AND transactions >= 0 AND units_sold >= 0 "
            "AND footfall >= 0 AND labour_cost >= 0 AND shrink_value >= 0 "
            "AND active_skus >= 0 AND in_stock_skus >= 0",
            name="chk_sdi_non_negative",
        ),
        Index("idx_store_daily_input_date", "business_date", "store_id"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    store_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("store.store_id"), nullable=False
    )
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    net_sales: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    transactions: Mapped[int] = mapped_column(Integer, nullable=False)
    units_sold: Mapped[int] = mapped_column(Integer, nullable=False)
    footfall: Mapped[int] = mapped_column(Integer, nullable=False)
    labour_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    shrink_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    active_skus: Mapped[int] = mapped_column(Integer, nullable=False)
    in_stock_skus: Mapped[int] = mapped_column(Integer, nullable=False)
    missing_pos_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    missing_footfall_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    def __repr__(self) -> str:
        return (
            f"<StoreDailyInputModel(store_id={self.store_id!r}, "
            f"business_date={self.business_date!r}, net_sales={self.net_sales})>"
        )