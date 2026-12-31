from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean
from .database import Base

class Locality(Base):
    __tablename__ = "localities"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)
    lat = Column(Float)
    lng = Column(Float)
    elevation_m = Column(Float)
    slope = Column(Float)
    drainage_capacity = Column(Float)
    drainage_blockage = Column(Float)
    rainfall_mm = Column(Float)
    rainfall_3hr_mm = Column(Float)
    rainfall_24hr_mm = Column(Float)
    water_level_cm = Column(Float)
    historical_flood_frequency = Column(Integer)
    previous_waterlogging_reports = Column(Integer)
    verified_incidents = Column(Integer, default=0)
    learning_adjustment = Column(Float, default=0)
    current_risk_score = Column(Float, default=0)
    current_risk_category = Column(String, default="Low")

class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True)
    locality = Column(String)
    risk_score = Column(Float)
    risk_category = Column(String)
    rainfall_mm = Column(Float)
    drainage_blockage = Column(Float)
    water_level_cm = Column(Float)
    contributing_factors = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class CitizenReport(Base):
    __tablename__ = "citizen_reports"
    id = Column(Integer, primary_key=True)
    report_id = Column(String, unique=True)
    citizen_name = Column(String)
    locality = Column(String)
    description = Column(Text)
    severity = Column(String)
    reported_at = Column(DateTime)
    photo_path = Column(String)
    status = Column(String, default="Pending")
    verification_notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True)
    locality = Column(String)
    category = Column(String)
    risk_score = Column(Float)
    message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

