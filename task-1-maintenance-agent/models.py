from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator


class IssueCategory(str, Enum):
    ELECTRICAL = "Electrical"
    MECHANICAL = "Mechanical"
    SENSOR = "Sensor"
    UNKNOWN = "Unknown"


class Priority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class ClassificationDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: IssueCategory
    priority: Priority


class ComplaintResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    complaint: str = Field(min_length=3, max_length=2000)
    category: IssueCategory
    priority: Priority
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("complaint")
    @classmethod
    def complaint_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Complaint must not be blank")
        if len(cleaned) < 3:
            raise ValueError("Complaint must contain at least 3 characters")
        return cleaned

    def to_json_dict(self) -> dict:
        return {
            "complaint": self.complaint,
            "category": self.category.value,
            "priority": self.priority.value,
            "created_at": self.created_at.isoformat(),
        }


class StoredComplaint(ComplaintResult):
    id: int = Field(gt=0)
