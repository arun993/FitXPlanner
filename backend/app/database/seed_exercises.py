"""Load the exercise library (app/data/exercises.py) into the database.

Idempotent: exercises are matched by slug, so running it again only applies changes.
Exercises that leave the library are deactivated, never deleted, because workout plans may
still refer to them.

    python -m app.database.seed_exercises
"""

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.data.exercises import EXERCISES, ExerciseSpec
from app.database.seed_foods import SeedReport, _assign
from app.database.session import get_session_factory
from app.models import Exercise, ExerciseEquipment

logger = logging.getLogger(__name__)


def _values(spec: ExerciseSpec) -> dict[str, Any]:
    return {
        "name": spec.name,
        "primary_muscle": spec.primary,
        "secondary_muscles": spec.secondary,
        "equipment": spec.equipment,
        "movement_pattern": spec.pattern,
        "difficulty": spec.difficulty,
        "is_compound": spec.compound,
        "is_timed": spec.timed,
        "is_unilateral": spec.unilateral,
        "is_regression": spec.regression,
        "instructions": "\n".join(spec.steps),
        "tips": spec.tip,
        "is_active": True,
    }


def seed_exercises(db: Session) -> SeedReport:
    report = SeedReport()
    existing = {
        exercise.slug: exercise
        for exercise in db.scalars(select(Exercise).options(selectinload(Exercise.needs)))
    }
    wanted = {spec.slug for spec in EXERCISES}
    for slug, exercise in existing.items():
        if slug not in wanted and exercise.is_active:
            exercise.is_active = False
            report.deactivated += 1
    for spec in EXERCISES:
        exercise = existing.get(spec.slug)
        created = exercise is None
        if exercise is None:
            exercise = Exercise(slug=spec.slug)
            db.add(exercise)
        changed = _assign(exercise, _values(spec))
        if {row.equipment for row in exercise.needs} != spec.needs:
            exercise.needs = [ExerciseEquipment(equipment=piece) for piece in sorted(spec.needs)]
            changed = True
        db.flush()
        if created:
            report.created += 1
        elif changed:
            report.updated += 1
        else:
            report.unchanged += 1
    db.commit()
    return report


def main() -> SeedReport:
    configure_logging(get_settings().log_level)
    with get_session_factory()() as db:
        report = seed_exercises(db)
    logger.info(
        "Exercise library: %d created, %d updated, %d unchanged, %d deactivated",
        report.created,
        report.updated,
        report.unchanged,
        report.deactivated,
    )
    return report


if __name__ == "__main__":
    main()
