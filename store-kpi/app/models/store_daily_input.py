from sqlalchemy import Column, String, Integer, Date, Numeric, ForeignKey, JSON

from app.base import Base


class StoreDailyInputModel(Base):
    __tablename__ = "store_daily_input"

    store_id = Column(String(20), ForeignKey("store.store_id"), primary_key=True)
    business_date = Column(Date, primary_key=True)

    net_sales = Column(Numeric(12, 2))
    transactions = Column(Integer)
    footfall = Column(Integer)
    labour_cost = Column(Numeric(12, 2))
    shrink_value = Column(Numeric(12, 2))
    active_skus = Column(Integer)
    in_stock_skus = Column(Integer)

    completeness_flags = Column(JSON)