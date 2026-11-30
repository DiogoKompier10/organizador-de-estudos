from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# Auth / Users
class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Assessments
class AssessmentBase(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    exam_date: date
    weight: float = Field(gt=0, le=100)
    score: float | None = Field(default=None, ge=0, le=10)


class AssessmentCreate(AssessmentBase):
    pass


class AssessmentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    exam_date: date | None = None
    weight: float | None = Field(default=None, gt=0, le=100)
    score: float | None = Field(default=None, ge=0, le=10)


class AssessmentOut(AssessmentBase):
    id: int
    discipline_id: int

    model_config = ConfigDict(from_attributes=True)


# Disciplines
class DisciplineBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    passing_grade: float = Field(default=6.0, ge=0, le=10)


class DisciplineCreate(DisciplineBase):
    pass


class DisciplineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    passing_grade: float | None = Field(default=None, ge=0, le=10)


class DisciplineSummary(BaseModel):
    id: int
    name: str
    passing_grade: float
    current_average: float | None
    graded_weight: float
    total_weight: float
    needed_score_on_remaining: float | None
    status: str

    model_config = ConfigDict(from_attributes=True)


class DisciplineOut(BaseModel):
    id: int
    name: str
    passing_grade: float
    owner_id: int
    assessments: list[AssessmentOut] = []
    summary: DisciplineSummary

    model_config = ConfigDict(from_attributes=True)
