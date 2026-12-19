from ._base import _PayloadModel

from typing import Any
from uuid import UUID

from sqlalchemy import Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


class Routine(_PayloadModel):
    name: str
    sets: int | float | None = None
    reps: int | float | None = None
    duration: str | None = None
    description: str | None = None
    exercises: list[str] | None = None


class WorkoutDay(_PayloadModel):
    day: str
    routines: list[Routine]


class WorkoutPlan(_PayloadModel):
    schedule: list[str]
    exercises: list[WorkoutDay]


class Meal(_PayloadModel):
    name: str
    foods: list[str]


class DietPlan(_PayloadModel):
    daily_calories: int | float
    meals: list[Meal]


class Plan(_PayloadModel):
    user_id: str
    name: str
    workout_plan: WorkoutPlan
    diet_plan: DietPlan
    is_active: bool


class PlanTable(SQLModel, table=True):
    __tablename__ = "plans"

    id: UUID | None = Field(
        default=None,
        primary_key=True,
        sa_column_kwargs={"server_default": text("gen_random_uuid()")},
    )
    user_id: str = Field(foreign_key="users.clerk_id", index=True, sa_type=Text)
    name: str = Field(sa_type=Text)
    workout_plan: dict[str, Any] = Field(sa_type=JSONB, nullable=False)
    diet_plan: dict[str, Any] = Field(sa_type=JSONB, nullable=False)
    is_active: bool = Field(index=True)