from sqlalchemy import Column, String, Integer, Date
from app.base import Base


class StoreModel(Base):
    __tablename__ = "store"

    store_id = Column(String(20), primary_key=True)
    format = Column(String(30), nullable=False)
    selling_area_sqft = Column(Integer, nullable=False)
    region = Column(String(50), nullable=False)
    opened_on = Column(Date, nullable=False)