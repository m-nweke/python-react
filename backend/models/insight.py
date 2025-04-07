from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from .base import Base

class Insight(Base):
    __tablename__ = "insights"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    type = Column(String)  # e.g. 'spending_trend', 'anomaly', etc.
    message = Column(String)
    generated_at = Column(DateTime)

    user = relationship("User", back_populates="insights")
