from datetime import datetime
from pydantic import BaseModel, Field

class SubmissionCreate(BaseModel):
    text: str = Field(min_length=8, max_length=5000)
    category: str = "Other"
    language: str = "English"
    location_name: str = "Pune"
    latitude: float = 18.5204
    longitude: float = 73.8567
    urgency: int = Field(default=3, ge=1, le=5)
    impact: int = Field(default=3, ge=1, le=5)

class SubmissionOut(SubmissionCreate):
    id: int
    priority_score: float
    keywords: list[str]
    ai_summary: str
    created_at: datetime
    class Config:
        from_attributes = True
