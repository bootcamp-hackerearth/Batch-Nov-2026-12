from dataclasses import dataclass, field
from datetime import date
from typing import Dict, Optional


@dataclass(frozen=True)
class Store:
    """
    Domain model representing a physical retail store from the 'store' master table.
    Provides format, selling area, and tenure attributes for fair comparison (F-05).
    """

    store_id: str
    format: str
    selling_area_sqft: float
    region: str
    opened_on: date

    def __post_init__(self) -> None:
        if not self.store_id or not self.store_id.strip():
            raise ValueError("store_id cannot be empty.")
        if not self.format or not self.format.strip():
            raise ValueError("format cannot be empty.")
        if self.selling_area_sqft <= 0:
            raise ValueError(
                f"selling_area_sqft must be > 0, got {self.selling_area_sqft}."
            )
        if not self.region or not self.region.strip():
            raise ValueError("region cannot be empty.")

    def is_open_on(self, business_date: date) -> bool:
        """Return True if the store was open on or before the given business_date."""
        return business_date >= self.opened_on

    def to_dict(self) -> dict:
        """Serialize store master record to a dictionary."""
        return {
            "store_id": self.store_id,
            "format": self.format,
            "selling_area_sqft": self.selling_area_sqft,
            "region": self.region,
            "opened_on": self.opened_on.isoformat(),
        }

    @classmethod
    def from_dict(cls, row: dict) -> "Store":
        """Construct a Store instance from a database row or dictionary."""
        opened = row["opened_on"]
        if isinstance(opened, str):
            opened = date.fromisoformat(opened)

        return cls(
            store_id=str(row["store_id"]),
            format=str(row["format"]),
            selling_area_sqft=float(row["selling_area_sqft"]),
            region=str(row["region"]),
            opened_on=opened,
        )


@dataclass
class StoreDailyInput:
    """
    Domain model representing raw daily operational feeds from 'store_daily_input'.
    Fields are Optional so missing feeds remain None (never coerced to 0) and are
    tracked explicitly via completeness_flags (F-02, R-03).
    """

    store_id: str
    business_date: date
    net_sales: Optional[float] = None
    transactions: Optional[int] = None
    footfall: Optional[int] = None
    labour_cost: Optional[float] = None
    shrink_value: Optional[float] = None
    active_skus: Optional[int] = None
    in_stock_skus: Optional[int] = None
    completeness_flags: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.store_id or not self.store_id.strip():
            raise ValueError("store_id cannot be empty.")

        # Validate non-negative values when feeds are present
        numeric_fields = {
            "net_sales": self.net_sales,
            "transactions": self.transactions,
            "footfall": self.footfall,
            "labour_cost": self.labour_cost,
            "shrink_value": self.shrink_value,
            "active_skus": self.active_skus,
            "in_stock_skus": self.in_stock_skus,
        }
        for field_name, val in numeric_fields.items():
            if val is not None and val < 0:
                raise ValueError(f"{field_name} cannot be negative, got {val}.")

        if (
            self.active_skus is not None
            and self.in_stock_skus is not None
            and self.in_stock_skus > self.active_skus
        ):
            raise ValueError(
                f"in_stock_skus ({self.in_stock_skus}) cannot exceed active_skus ({self.active_skus})."
            )

    @property
    def has_pos_data(self) -> bool:
        """True when core POS metrics (net_sales and transactions) are present."""
        return self.net_sales is not None and self.transactions is not None

    @property
    def has_footfall_data(self) -> bool:
        """True when footfall sensor feed is present."""
        return self.footfall is not None

    @property
    def is_complete(self) -> bool:
        """True when all 7 operational input metrics are populated."""
        return all(
            v is not None
            for v in (
                self.net_sales,
                self.transactions,
                self.footfall,
                self.labour_cost,
                self.shrink_value,
                self.active_skus,
                self.in_stock_skus,
            )
        )

    def to_dict(self) -> dict:
        """Serialize daily input record to a dictionary."""
        return {
            "store_id": self.store_id,
            "business_date": self.business_date.isoformat(),
            "net_sales": self.net_sales,
            "transactions": self.transactions,
            "footfall": self.footfall,
            "labour_cost": self.labour_cost,
            "shrink_value": self.shrink_value,
            "active_skus": self.active_skus,
            "in_stock_skus": self.in_stock_skus,
            "completeness_flags": dict(self.completeness_flags),
        }

    @classmethod
    def from_dict(cls, row: dict) -> "StoreDailyInput":
        """Construct a StoreDailyInput instance from a DB row, CSV dict, or JSON payload."""
        b_date = row["business_date"]
        if isinstance(b_date, str):
            b_date = date.fromisoformat(b_date)

        def _opt_float(val) -> Optional[float]:
            return None if val in (None, "", "NULL") else float(val)

        def _opt_int(val) -> Optional[int]:
            return None if val in (None, "", "NULL") else int(val)

        flags = row.get("completeness_flags") or {}
        if isinstance(flags, str):
            import json
            flags = json.loads(flags)

        return cls(
            store_id=str(row["store_id"]),
            business_date=b_date,
            net_sales=_opt_float(row.get("net_sales")),
            transactions=_opt_int(row.get("transactions")),
            footfall=_opt_int(row.get("footfall")),
            labour_cost=_opt_float(row.get("labour_cost")),
            shrink_value=_opt_float(row.get("shrink_value")),
            active_skus=_opt_int(row.get("active_skus")),
            in_stock_skus=_opt_int(row.get("in_stock_skus")),
            completeness_flags=dict(flags),
        )