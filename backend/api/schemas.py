from typing import Optional
from pydantic import BaseModel, EmailStr, Field

class PackageCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    destination_id: int = Field(..., gt=0)
    duration_days: int = Field(..., ge=1, le=30)
    price: float = Field(..., gt=0)
    capacity: int = Field(..., ge=1, le=100)
    description: str = Field(default="", max_length=300)

class BookingCreate(BaseModel):
    package_id: int = Field(..., gt=0)
    customer_name: str = Field(..., min_length=3, max_length=80)
    email: EmailStr
    participants: int = Field(..., ge=1, le=50)
    visit_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")

class ReviewCreate(BaseModel):
    customer_name: str = Field(..., min_length=3, max_length=80)
    rating: int = Field(..., ge=1, le=5)
    text: str = Field(..., min_length=10, max_length=500)
