from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Organization

DEMO_ORG_NAME = "Demo business"


def _find(db: Session, name: str) -> Organization | None:
    return db.scalar(select(Organization).where(Organization.name == name))


def get_or_create_organization(db: Session, name: str) -> Organization:
    """Return the organization, creating it if needed.

    Safe when several requests arrive at once on an empty database: the unique name
    constraint lets exactly one insert win, and the others simply read the winner's row.
    """
    org = _find(db, name)
    if org is not None:
        return org
    try:
        db.add(Organization(name=name))
        db.commit()
    except IntegrityError:
        db.rollback()
    org = _find(db, name)
    if org is None:  # pragma: no cover - the row exists after either branch above
        raise RuntimeError(f"Could not create organization {name!r}")
    return org


def get_current_organization(db: Annotated[Session, Depends(get_db)]) -> Organization:
    """The workspace for the current request.

    Until login arrives, every request belongs to one shared demo workspace. Every query
    already filters by organization_id, so adding real users later only changes this function.
    """
    return get_or_create_organization(db, DEMO_ORG_NAME)
