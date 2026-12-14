from sqlalchemy import Column, String, Integer, Date, Numeric, JSON, ForeignKey
from database.kpi_definition_model import Base

class StoreModel(Base):
    __tablename__ = "store"
    store_id = Column(String(50), primary_key=True)
    format = Column(String(50), nullable=False)
    selling_area_sqft = Column(Integer, nullable=False)
    region = Column(String(50), nullable=False)
    opened_on = Column(Date, nullable=False)

class StoreDailyInputModel(Base):
    __tablename__ = "store_daily_input"
    store_id = Column(String(50), ForeignKey("store.store_id"), primary_key=True)
    business_date = Column(Date, primary_key=True)
    net_sales = Column(Numeric(14, 2), nullable=True)
    transactions = Column(Integer, nullable=True)
    footfall = Column(Integer, nullable=True)
    labour_cost = Column(Numeric(14, 2), nullable=True)
    shrink_value = Column(Numeric(14, 2), nullable=True)
    active_skus = Column(Integer, nullable=True)
    in_stock_skus = Column(Integer, nullable=True)
    completeness_flags = Column(JSON, nullable=True)