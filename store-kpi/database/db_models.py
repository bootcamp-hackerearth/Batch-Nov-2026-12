
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    Date,
    DateTime,
    Numeric,
    ForeignKey,
    ForeignKeyConstraint,
    JSON,
    PrimaryKeyConstraint,
)

from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


# ==========================================
# 1. KPI DEFINITION
# ==========================================

class KPIDefinitionModel(Base):

    __tablename__ = "kpi_definition"

    kpi_id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True
    )

    version: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    formula: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    unit: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    higher_is_better: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    owner: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    effective_from: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    # Additional fields used by your current
    # KPI computation implementation.
    numerator_source: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    denominator_source: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )


# ==========================================
# 2. STORE
# ==========================================

class StoreModel(Base):

    __tablename__ = "store"

    store_id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True
    )

    format: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    selling_area_sqft: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    region: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    opened_on: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )


# ==========================================
# 3. STORE DAILY INPUT
# ==========================================

class StoreDailyInputModel(Base):

    __tablename__ = "store_daily_input"

    store_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("store.store_id", ondelete="RESTRICT"),
        nullable=False
    )

    business_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    net_sales: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    transactions: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    footfall: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    labour_cost: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    shrink_value: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    active_skus: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    in_stock_skus: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    completeness_flags: Mapped[dict] = mapped_column(
        JSON,
        nullable=False
    )

    __table_args__ = (
        PrimaryKeyConstraint(
            "store_id",
            "business_date"
        ),
    )


# ==========================================
# 4. KPI VALUE
# ==========================================

class KPIValueModel(Base):

    __tablename__ = "kpi_value"

    store_id: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    business_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    kpi_id: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    kpi_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    value: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 4),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    computed_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    __table_args__ = (
        PrimaryKeyConstraint(
            "store_id",
            "business_date",
            "kpi_id",
            "kpi_version"
        ),

        ForeignKeyConstraint(
            ["store_id"],
            ["store.store_id"],
            ondelete="RESTRICT"
        ),

        ForeignKeyConstraint(
            ["kpi_id", "kpi_version"],
            ["kpi_definition.kpi_id",
             "kpi_definition.version"],
            ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["store_id", "business_date"],
            ["store_daily_input.store_id",
             "store_daily_input.business_date"],
            ondelete="RESTRICT"
)
    )


# ==========================================
# 5. TARGET
# ==========================================

class TargetModel(Base):

    __tablename__ = "target"

    format: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    month: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    kpi_id: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    target_value: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False
    )

    __table_args__ = (
        PrimaryKeyConstraint(
            "format",
            "month",
            "kpi_id"
        ),
    )
