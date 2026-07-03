"""KB detail + paginated documents API."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.api_v1.knowledge_base import get_knowledge_base, list_knowledge_base_documents
from app.models.knowledge import Document, KnowledgeBase, ProcessingTask
from app.models.user import User
from app.services.kb_documents import list_kb_documents


@pytest.fixture
def kb_docs_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    User.__table__.create(bind=engine, checkfirst=True)
    KnowledgeBase.__table__.create(bind=engine, checkfirst=True)
    Document.__table__.create(bind=engine, checkfirst=True)
    ProcessingTask.__table__.create(bind=engine, checkfirst=True)
    Session = sessionmaker(bind=engine)
    session = Session()

    owner = User(
        email="owner@example.com",
        username="owner",
        hashed_password="hash",
        is_superuser=True,
    )
    session.add(owner)
    session.commit()
    session.refresh(owner)

    kb = KnowledgeBase(name="Docs KB", user_id=owner.id, is_system=False)
    session.add(kb)
    session.commit()
    session.refresh(kb)

    for index in range(5):
        doc = Document(
            file_path=f"/kb_{kb.id}/file{index}.pdf",
            file_name=f"alpha-{index}.pdf" if index < 3 else f"beta-{index}.pdf",
            file_size=100 + index,
            content_type="application/pdf",
            file_hash=f"hash-{index}",
            knowledge_base_id=kb.id,
        )
        session.add(doc)
        session.flush()
        session.add(
            ProcessingTask(
                knowledge_base_id=kb.id,
                document_id=doc.id,
                status="completed" if index % 2 == 0 else "failed",
                progress=100,
            )
        )
        session.add(
            ProcessingTask(
                knowledge_base_id=kb.id,
                document_id=doc.id,
                status="processing",
                progress=50,
            )
        )
    session.commit()

    yield session, owner, kb
    session.close()


class TestListKbDocuments:
    def test_pagination_and_latest_task(self, kb_docs_session):
        session, _owner, kb = kb_docs_session

        page = list_kb_documents(
            session, kb.id, kb.uuid, skip=0, limit=2, search_query=None
        )
        assert page.total == 5
        assert len(page.items) == 2
        assert page.items[0].latest_task is not None
        assert page.items[0].latest_task.status == "processing"

    def test_search_filters_file_name(self, kb_docs_session):
        session, _owner, kb = kb_docs_session

        page = list_kb_documents(
            session, kb.id, kb.uuid, skip=0, limit=10, search_query="beta"
        )
        assert page.total == 2
        assert all("beta" in item.file_name for item in page.items)


class TestKbDetailAndDocumentsRoutes:
    def test_detail_has_document_count_not_documents(self, kb_docs_session):
        session, owner, kb = kb_docs_session

        detail = get_knowledge_base(db=session, kb_uuid=kb.uuid, current_user=owner)
        assert detail.document_count == 5
        assert "documents" not in detail.model_dump()

    def test_documents_route_matches_service(self, kb_docs_session):
        session, owner, kb = kb_docs_session

        page = list_knowledge_base_documents(
            db=session,
            kb_uuid=kb.uuid,
            current_user=owner,
            skip=1,
            limit=2,
            q=None,
        )
        assert page.total == 5
        assert page.skip == 1
        assert len(page.items) == 2
