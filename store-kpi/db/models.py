from datetime import date, datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class KPIDefinitionORM(Base):
    __tablename__ = "kpi_definition"

    kpi_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    formula: Mapped[str] = mapped_column(String(255), nullable=False)
    numerator_source: Mapped[str] = mapped_column(String(64), nullable=False)
    denominator_source: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    higher_is_better: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    owner: Mapped[str] = mapped_column(String(100), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    kpi_values: Mapped[List["KPIValueORM"]] = relationship(back_populates="definition")

    __table_args__ = (
        CheckConstraint("version >= 1", name="chk_kpi_version"),
        CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name="chk_kpi_effective_dates",
        ),
        Index(
            "idx_kpi_definition_effective_dates",
            "kpi_id",
            "effective_from",
            "effective_to",
        ),
    )


class StoreORM(Base):
    __tablename__ = "store"

    store_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    format: Mapped[str] = mapped_column(String(50), nullable=False)
    selling_area_sqft: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    region: Mapped[str] = mapped_column(String(50), nullable=False)
    opened_on: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    daily_inputs: Mapped[List["StoreDailyInputORM"]] = relationship(
        back_populates="store", cascade="all, delete-orphan"
    )
    kpi_values: Mapped[List["KPIValueORM"]] = relationship(
        back_populates="store", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("selling_area_sqft > 0", name="chk_store_selling_area"),
        Index("idx_store_format_region", "format", "region"),
    )


class StoreDailyInputORM(Base):
    __tablename__ = "store_daily_input"

    store_id: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("store.store_id", onupdate="CASCADE", ondelete="RESTRICT"),
        primary_key=True,
    )
    business_date: Mapped[date] = mapped_column(Date, primary_key=True)
    net_sales: Mapped[Optional[float]] = mapped_column(Numeric(14, 2), nullable=True)
    transactions: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    footfall: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    labour_cost: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    shrink_value: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    active_skus: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    in_stock_skus: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completeness_flags: Mapped[Dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    store: Mapped["StoreORM"] = relationship(back_populates="daily_inputs")

    __table_args__ = (
        CheckConstraint(
            "net_sales IS NULL OR net_sales >= 0", name="chk_daily_net_sales"
        ),
        CheckConstraint(
            "transactions IS NULL OR transactions >= 0", name="chk_daily_transactions"
        ),
        CheckConstraint(
            "footfall IS NULL OR footfall >= 0", name="chk_daily_footfall"
        ),
        CheckConstraint(
            "labour_cost IS NULL OR labour_cost >= 0", name="chk_daily_labour_cost"
        ),
        CheckConstraint(
            "shrink_value IS NULL OR shrink_value >= 0", name="chk_daily_shrink_value"
        ),
        CheckConstraint(
            "active_skus IS NULL OR active_skus >= 0", name="chk_daily_active_skus"
        ),
        CheckConstraint(
            "in_stock_skus IS NULL OR in_stock_skus >= 0", name="chk_daily_in_stock_skus"
        ),
        CheckConstraint(
            "active_skus IS NULL OR in_stock_skus IS NULL OR in_stock_skus <= active_skus",
            name="chk_daily_sku_bounds",
        ),
        Index("idx_store_daily_input_date", "business_date"),
    )


class TargetORM(Base):
    __tablename__ = "target"

    format: Mapped[str] = mapped_column(String(50), primary_key=True)
    month: Mapped[str] = mapped_column(String(7), primary_key=True)
    kpi_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    target_value: Mapped[float] = mapped_column(Numeric(14, 4), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "month REGEXP '^[0-9]{4}-(0[1-9]|1[0-2])$'",
            name="chk_target_month_format",
        ),
        CheckConstraint("target_value >= 0", name="chk_target_non_negative"),
        Index("idx_target_kpi_month", "kpi_id", "month"),
    )


class KPIValueORM(Base):
    __tablename__ = "kpi_value"

    store_id: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("store.store_id", onupdate="CASCADE", ondelete="RESTRICT"),
        primary_key=True,
    )
    business_date: Mapped[date] = mapped_column(Date, primary_key=True)
    kpi_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    kpi_version: Mapped[int] = mapped_column(Integer, primary_key=True)
    value: Mapped[Optional[float]] = mapped_column(Numeric(14, 4), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="INCOMPLETE"
    )
    computed_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    store: Mapped["StoreORM"] = relationship(back_populates="kpi_values")
    definition: Mapped["KPIDefinitionORM"] = relationship(back_populates="kpi_values")

    __table_args__ = (
        ForeignKeyConstraint(
            ["kpi_id", "kpi_version"],
            ["kpi_definition.kpi_id", "kpi_definition.version"],
            onupdate="CASCADE",
            ondelete="RESTRICT",
            name="fk_kpi_value_definition",
        ),
        CheckConstraint("kpi_version >= 1", name="chk_kpi_value_version"),
        CheckConstraint(
            "status IN ('ON_TRACK', 'WATCH', 'OFF_TRACK', 'INCOMPLETE', 'NO_TARGET')",
            name="chk_kpi_value_status",
        ),
        CheckConstraint(
            "value IS NOT NULL OR status NOT IN ('ON_TRACK', 'WATCH', 'OFF_TRACK')",
            name="chk_kpi_value_null_consistency",
        ),
        Index("idx_kpi_value_date_kpi", "business_date", "kpi_id", "kpi_version"),
    )