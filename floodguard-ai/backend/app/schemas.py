from pydantic import BaseModel, Field
from typing import Optional

class PredictionInput(BaseModel):
    locality: str
    rainfall_mm: float = Field(ge=0)
    rainfall_3hr_mm: float = Field(ge=0)
    rainfall_24hr_mm: float = Field(ge=0)
    elevation_m: Optional[float] = None
    slope: Optional[float] = None
    drainage_capacity: Optional[float] = None
    drainage_blockage: Optional[float] = Field(default=None, ge=0, le=100)
    water_level_cm: float = Field(ge=0)
    historical_flood_frequency: Optional[int] = Field(default=None, ge=0)
    previous_waterlogging_reports: Optional[int] = Field(default=None, ge=0)

class VerifyInput(BaseModel):
    notes: Optional[str] = ""

