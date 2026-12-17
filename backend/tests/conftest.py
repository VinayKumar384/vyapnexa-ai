from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registers the tables)
from app.core.config import Settings, get_settings
from app.db.session import Base, get_db
from app.main import app
from app.models import Organization

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "app" / "sample_data"


@pytest.fixture
def engine() -> Engine:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(environment="test", bronze_dir=str(tmp_path / "bronze"))


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with Session(engine) as session:
        yield session


@pytest.fixture
def org(db: Session) -> Organization:
    organization = Organization(name="Test shop")
    db.add(organization)
    db.commit()
    return organization


@pytest.fixture
def api_client(engine: Engine, settings: Settings) -> Iterator[TestClient]:
    def override_db() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: settings
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def demo_csv() -> bytes:
    return (SAMPLE_DIR / "demo_shop_sales.csv").read_bytes()
