"""DELETE /api/workflows/{uuid} integration (requires PostgreSQL)."""

from __future__ import annotations

import os
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core import security
from app.core.config import settings
from app.core.security import get_current_user
from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.models.workflow import WorkflowDefinition, WorkflowRun


def _postgres_available() -> bool:
    os.environ.setdefault("POSTGRES_SERVER", "localhost")
    try:
        engine = create_engine(settings.get_database_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _postgres_available(),
    reason="PostgreSQL not available for workflow delete integration test",
)


@pytest.fixture
def workflow_delete_client():
    os.environ.setdefault("POSTGRES_SERVER", "localhost")
    engine = create_engine(settings.get_database_url)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    db = session_factory()
    user = db.query(User).first()
    if not user:
        db.close()
        pytest.skip("No user in database")

    user_uuid = user.uuid
    user_id = user.id

    wf = WorkflowDefinition(
        user_id=user_id,
        template_key="test_delete_api",
        name="__test_delete_api__",
        config={},
        resolved_steps=[],
    )
    db.add(wf)
    db.commit()
    db.refresh(wf)

    run = WorkflowRun(
        workflow_id=wf.id,
        user_id=user_id,
        status="completed",
        input={},
        template_key="test_delete_api",
        definition_snapshot={},
    )
    db.add(run)
    db.commit()

    wf_uuid = wf.uuid
    wf_id = wf.id
    run_id = run.id
    db.close()

    token = security.create_access_token(
        {"sub": user_uuid},
        expires_delta=timedelta(minutes=5),
    )

    app.dependency_overrides[get_db] = override_get_db

    def override_current_user():
        db_user = session_factory().query(User).filter(User.id == user_id).first()
        assert db_user is not None
        return db_user

    app.dependency_overrides[get_current_user] = override_current_user

    client = TestClient(app)
    yield client, token, wf_uuid, wf_id, run_id, session_factory

    app.dependency_overrides.clear()


class TestWorkflowDeleteApi:
    def test_delete_returns_204_and_cascades_runs(
        self, workflow_delete_client
    ) -> None:
        client, token, wf_uuid, wf_id, run_id, session_factory = (
            workflow_delete_client
        )

        response = client.delete(
            f"/api/workflows/{wf_uuid}",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 204
        assert response.content == b""

        db = session_factory()
        try:
            assert db.query(WorkflowDefinition).filter_by(id=wf_id).first() is None
            assert db.query(WorkflowRun).filter_by(id=run_id).first() is None
        finally:
            db.close()

    def test_delete_unknown_uuid_returns_404(
        self, workflow_delete_client
    ) -> None:
        client, token, _, wf_id, run_id, session_factory = workflow_delete_client

        response = client.delete(
            "/api/workflows/000000000000000000000000",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 404

        db = session_factory()
        try:
            assert db.query(WorkflowDefinition).filter_by(id=wf_id).first() is not None
            assert db.query(WorkflowRun).filter_by(id=run_id).first() is not None
            db.delete(db.query(WorkflowDefinition).filter_by(id=wf_id).first())
            db.commit()
        finally:
            db.close()
