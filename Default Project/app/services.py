from app.models import Assessment, Discipline
from app.schemas import DisciplineSummary


def calculate_discipline_summary(discipline: Discipline) -> DisciplineSummary:
    assessments: list[Assessment] = discipline.assessments or []
    total_weight = sum(a.weight for a in assessments)
    graded = [a for a in assessments if a.score is not None]
    graded_weight = sum(a.weight for a in graded)

    current_average = None
    if graded_weight > 0:
        current_average = sum((a.score or 0) * a.weight for a in graded) / graded_weight

    remaining_weight = sum(a.weight for a in assessments if a.score is None)
    needed_score_on_remaining = None
    status = "no_assessments"

    if not assessments:
        status = "no_assessments"
    elif total_weight <= 0:
        status = "invalid_weights"
    else:
        # Required points over the full weight to reach passing grade.
        required_total = discipline.passing_grade * total_weight
        achieved = sum((a.score or 0) * a.weight for a in graded)

        if remaining_weight > 0:
            needed = (required_total - achieved) / remaining_weight
            needed_score_on_remaining = round(max(0.0, needed), 2)
            if needed <= 0:
                status = "passed"
            elif needed > 10:
                status = "unreachable"
            else:
                status = "in_progress"
        else:
            final_avg = achieved / total_weight if total_weight else 0
            needed_score_on_remaining = 0.0
            status = "passed" if final_avg >= discipline.passing_grade else "failed"

    return DisciplineSummary(
        id=discipline.id,
        name=discipline.name,
        passing_grade=discipline.passing_grade,
        current_average=round(current_average, 2) if current_average is not None else None,
        graded_weight=round(graded_weight, 2),
        total_weight=round(total_weight, 2),
        needed_score_on_remaining=needed_score_on_remaining,
        status=status,
    )
