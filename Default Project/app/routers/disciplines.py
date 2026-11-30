from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models import Assessment, Discipline, User
from app.schemas import (
    AssessmentCreate,
    AssessmentOut,
    AssessmentUpdate,
    DisciplineCreate,
    DisciplineOut,
    DisciplineSummary,
    DisciplineUpdate,
)
from app.services import calculate_discipline_summary

router = APIRouter(prefix="/disciplines", tags=["disciplines"])


def _get_owned_discipline(db: Session, discipline_id: int, user: User) -> Discipline:
    discipline = db.scalar(
        select(Discipline)
        .options(selectinload(Discipline.assessments))
        .where(Discipline.id == discipline_id, Discipline.owner_id == user.id)
    )
    if not discipline:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Discipline not found")
    return discipline


def _discipline_to_out(discipline: Discipline) -> DisciplineOut:
    summary = calculate_discipline_summary(discipline)
    return DisciplineOut(
        id=discipline.id,
        name=discipline.name,
        passing_grade=discipline.passing_grade,
        owner_id=discipline.owner_id,
        assessments=[AssessmentOut.model_validate(a) for a in discipline.assessments],
        summary=summary,
    )


@router.get("", response_model=list[DisciplineSummary])
def list_disciplines(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    disciplines = db.scalars(
        select(Discipline)
        .options(selectinload(Discipline.assessments))
        .where(Discipline.owner_id == current_user.id)
        .order_by(Discipline.name)
    ).all()
    return [calculate_discipline_summary(d) for d in disciplines]


@router.post("", response_model=DisciplineOut, status_code=status.HTTP_201_CREATED)
def create_discipline(
    payload: DisciplineCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exists = db.scalar(
        select(Discipline).where(Discipline.owner_id == current_user.id, Discipline.name == payload.name)
    )
    if exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Discipline already exists")
    discipline = Discipline(
        name=payload.name,
        passing_grade=payload.passing_grade,
        owner_id=current_user.id,
    )
    db.add(discipline)
    db.commit()
    db.refresh(discipline)
    discipline.assessments = []
    return _discipline_to_out(discipline)


@router.get("/{discipline_id}", response_model=DisciplineOut)
def get_discipline(
    discipline_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    discipline = _get_owned_discipline(db, discipline_id, current_user)
    return _discipline_to_out(discipline)


@router.put("/{discipline_id}", response_model=DisciplineOut)
def update_discipline(
    discipline_id: int,
    payload: DisciplineUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    discipline = _get_owned_discipline(db, discipline_id, current_user)
    if payload.name and payload.name != discipline.name:
        exists = db.scalar(
            select(Discipline).where(
                Discipline.owner_id == current_user.id,
                Discipline.name == payload.name,
                Discipline.id != discipline.id,
            )
        )
        if exists:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Discipline already exists")
        discipline.name = payload.name
    if payload.passing_grade is not None:
        discipline.passing_grade = payload.passing_grade
    db.commit()
    db.refresh(discipline)
    return _discipline_to_out(discipline)


@router.delete("/{discipline_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_discipline(
    discipline_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    discipline = _get_owned_discipline(db, discipline_id, current_user)
    db.delete(discipline)
    db.commit()
    return None


# Assessments (nested under discipline)
@router.post(
    "/{discipline_id}/assessments",
    response_model=AssessmentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_assessment(
    discipline_id: int,
    payload: AssessmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    discipline = _get_owned_discipline(db, discipline_id, current_user)
    assessment = Assessment(discipline_id=discipline.id, **payload.model_dump())
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


@router.put("/{discipline_id}/assessments/{assessment_id}", response_model=AssessmentOut)
def update_assessment(
    discipline_id: int,
    assessment_id: int,
    payload: AssessmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned_discipline(db, discipline_id, current_user)
    assessment = db.scalar(
        select(Assessment).where(
            Assessment.id == assessment_id, Assessment.discipline_id == discipline_id
        )
    )
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(assessment, field, value)
    db.commit()
    db.refresh(assessment)
    return assessment


@router.delete("/{discipline_id}/assessments/{assessment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_assessment(
    discipline_id: int,
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_owned_discipline(db, discipline_id, current_user)
    assessment = db.scalar(
        select(Assessment).where(
            Assessment.id == assessment_id, Assessment.discipline_id == discipline_id
        )
    )
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found")
    db.delete(assessment)
    db.commit()
    return None
