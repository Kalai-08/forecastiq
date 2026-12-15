import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

import app.models  # noqa: F401
from app.main import app
from app.core.database import get_db, Base

@pytest.fixture
def client():
    connect_args = {"check_same_thread": False}

    engine = create_engine(
        "sqlite://",
        connect_args=connect_args,
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()

@pytest.fixture
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    with sessionmaker(bind=engine, autoflush=False)() as session:
        yield session
    engine.dispose()

@pytest.fixture
def audit_db(client):
    override_get_db = app.dependency_overrides[get_db]
    gen = override_get_db()
    db = next(gen)

    yield db

    db.close()
