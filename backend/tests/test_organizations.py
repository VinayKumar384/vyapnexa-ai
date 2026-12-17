from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Organization
from app.services.organizations import get_or_create_organization


def test_creates_the_organization_once(db: Session) -> None:
    first = get_or_create_organization(db, "Shop")
    second = get_or_create_organization(db, "Shop")

    assert first.id == second.id
    assert db.scalar(select(func.count()).select_from(Organization)) == 1


def test_survives_losing_the_race_to_another_request(db: Session, engine: Any) -> None:
    """Two requests both see 'no organization'; the second insert hits the unique constraint."""
    with Session(engine) as other_request:
        winner = get_or_create_organization(other_request, "Shop")

    class StaleSession(Session):
        """Its first lookup misses, as if it ran just before the other request committed."""

        missed = False

        def scalar(self, *args: Any, **kwargs: Any) -> Any:
            if not self.missed:
                self.missed = True
                return None
            return super().scalar(*args, **kwargs)

    with StaleSession(engine) as losing_request:
        found = get_or_create_organization(losing_request, "Shop")

    assert found.id == winner.id
    assert db.scalar(select(func.count()).select_from(Organization)) == 1
