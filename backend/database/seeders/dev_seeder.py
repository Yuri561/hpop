"""Synthetic development seeder using Faker (never use real candidate/minor PII).

Usage:
    python -m database.seeders.dev_seeder --count 5 --seed 42 --allow-seed
"""
import argparse
import os

from sqlalchemy.orm import Session

from database.factories import (
    build_application,
    build_candidate,
    build_candidate_media,
    build_payment,
    make_faker,
)
from database.session import get_session_factory
from enums.media_enums import MediaKind


class SeederSafetyError(RuntimeError):
    """Raised when attempting to seed without explicit opt-in."""


def seed_dev_data(
    session: Session,
    *,
    count: int = 5,
    seed: int = 42,
    allow_seed: bool = False,
) -> dict[str, int]:
    """Insert synthetic candidates, applications, media metadata, and payments."""
    env_allowed = os.getenv("HPOP_ALLOW_SEED", "").strip().lower() in {"1", "true", "yes"}
    if not (allow_seed or env_allowed):
        raise SeederSafetyError(
            "Refusing to seed database without explicit opt-in (--allow-seed or HPOP_ALLOW_SEED=true)."
        )
    if count <= 0:
        raise ValueError("count must be a positive integer.")

    fake = make_faker(seed=seed)
    counts = {"candidates": 0, "applications": 0, "media": 0, "payments": 0}
    candidates = []
    applications = []
    dependents = []

    for _ in range(count):
        candidate = build_candidate(fake)
        application = build_application(candidate.id, fake=fake)
        photo = build_candidate_media(application.id, fake=fake, kind=MediaKind.PHOTO)
        video = build_candidate_media(application.id, fake=fake, kind=MediaKind.AUDITION_VIDEO)
        payment = build_payment(application.id, age=candidate.age, fake=fake)

        candidates.append(candidate)
        applications.append(application)
        dependents.extend([photo, video, payment])
        counts["candidates"] += 1
        counts["applications"] += 1
        counts["media"] += 2
        counts["payments"] += 1

    # Flush in FK dependency order (no ORM relationship() declarations required).
    session.add_all(candidates)
    session.flush()
    session.add_all(applications)
    session.flush()
    session.add_all(dependents)
    session.commit()
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed synthetic H-POP development records.")
    parser.add_argument("--count", type=int, default=5, help="Number of candidates to seed.")
    parser.add_argument("--seed", type=int, default=42, help="Faker random seed.")
    parser.add_argument(
        "--allow-seed",
        action="store_true",
        help="Required confirmation flag to prevent accidental seeding.",
    )
    args = parser.parse_args()

    session_factory = get_session_factory()
    with session_factory() as session:
        summary = seed_dev_data(
            session,
            count=args.count,
            seed=args.seed,
            allow_seed=args.allow_seed,
        )
    print(f"Seeded synthetic dev data: {summary}")


if __name__ == "__main__":
    main()
