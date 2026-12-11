from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

TodoPriority = Literal["low", "medium", "high"]
TodoStatus = Literal["pending", "inprogress", "completed"]


class TodoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    description: str = Field(default="", max_length=500)
    priority: TodoPriority = "medium"
    status: TodoStatus = "pending"

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Title cannot be blank")
        return trimmed

    @field_validator("description")
    @classmethod
    def trim_description(cls, value: str) -> str:
        return value.strip()


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    priority: Optional[TodoPriority] = None
    status: Optional[TodoStatus] = None
    completed: Optional[bool] = None

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Title cannot be blank")
        return trimmed

    @field_validator("description")
    @classmethod
    def trim_description(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if value is not None else None


class TodoResponse(BaseModel):
    id: str
    title: str
    description: str
    priority: TodoPriority
    status: TodoStatus
    completed: bool
    createdAt: datetime
    updatedAt: datetime
