from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class KpiDefinitionModel(Base):
    __tablename__ = "kpi_definition"
    __table_args__ = (
        UniqueConstraint("kpi_id", "version", name="uq_kpi_definition_id_version"),
        UniqueConstraint("kpi_id", "effective_from", name="uq_kpi_definition_id_effective_from"),
        CheckConstraint("version > 0", name="chk_kpi_definition_version_positive"),
        Index("idx_kpi_definition_lookup", "kpi_id", "effective_from"),
    )

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    kpi_id: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    formula_text: Mapped[str] = mapped_column(String(500), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    higher_is_better: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    owner: Mapped[str] = mapped_column(String(120), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    def __repr__(self) -> str:
        return (
            f"<KpiDefinitionModel(kpi_id={self.kpi_id!r}, version={self.version}, "
            f"effective_from={self.effective_from!r})>"
        )
    