from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class PlantBase(BaseModel):
    name: str
    description: str
    watering_interval_days: int
    image_url: str | None = None
    light_requirements: str | None = None  
    temperature_range: str | None = None

# НОВОЕ: Для создания растения админом
class PlantCreate(PlantBase):
    pass

# НОВОЕ: Для обновления растения админом (все поля необязательны)
class PlantUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    watering_interval_days: Optional[int] = None

class PlantResponse(PlantBase):
    id: int

    class Config:
        from_attributes = True


class UserPlantCreate(BaseModel):
    plant_id: int
    custom_name: str | None = None

class UserPlantResponse(BaseModel):
    id: int
    custom_name: str | None
    last_watered_at: datetime
    next_watering_at: datetime
    plant: PlantResponse

    class Config:
        from_attributes = True