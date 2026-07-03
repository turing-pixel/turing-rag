"""Knowledge base list endpoint: document_count aggregation (A1/A3)."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.api_v1.knowledge_base import get_knowledge_bases
from app.models.knowledge import Document, KnowledgeBase
from app.models.user import User
from app.services.kb_access import list_readable_knowledge_bases_with_counts
from app.services.kb_response import serialize_kb_list_item


@pytest.fixture
def kb_list_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    User.__table__.create(bind=engine, checkfirst=True)
    KnowledgeBase.__table__.create(bind=engine, checkfirst=True)
    Document.__table__.create(bind=engine, checkfirst=True)
    Session = sessionmaker(bind=engine)
    session = Session()

    owner = User(
        email="owner@example.com",
        username="owner",
        hashed_password="hash",
        is_superuser=True,
    )
    member = User(
        email="member@example.com",
        username="member",
        hashed_password="hash",
        is_superuser=False,
    )
    session.add_all([owner, member])
    session.commit()
    session.refresh(owner)
    session.refresh(member)

    private_kb = KnowledgeBase(name="Private", user_id=owner.id, is_system=False)
    system_kb = KnowledgeBase(name="System", user_id=owner.id, is_system=True)
    empty_kb = KnowledgeBase(name="Empty", user_id=owner.id, is_system=False)
    session.add_all([private_kb, system_kb, empty_kb])
    session.commit()
    session.refresh(private_kb)
    session.refresh(system_kb)
    session.refresh(empty_kb)

    for index in range(3):
        session.add(
            Document(
                file_path=f"/kb_{private_kb.id}/doc{index}.pdf",
                file_name=f"doc{index}.pdf",
                file_size=100,
                content_type="application/pdf",
                file_hash=f"hash-private-{index}",
                knowledge_base_id=private_kb.id,
            )
        )
    session.add(
        Document(
            file_path=f"/kb_{system_kb.id}/policy.pdf",
            file_name="policy.pdf",
            file_size=200,
            content_type="application/pdf",
            file_hash="hash-system-1",
            knowledge_base_id=system_kb.id,
        )
    )
    session.commit()

    yield session, owner, member, private_kb, system_kb, empty_kb
    session.close()


class TestListReadableKnowledgeBasesWithCounts:
    def test_returns_counts_in_one_query_shape(self, kb_list_session):
        session, owner, member, private_kb, system_kb, empty_kb = kb_list_session

        owner_rows = list_readable_knowledge_bases_with_counts(session, owner.id)
        by_uuid = {kb.uuid: count for kb, count in owner_rows}

        assert by_uuid[private_kb.uuid] == 3
        assert by_uuid[system_kb.uuid] == 1
        assert by_uuid[empty_kb.uuid] == 0
        assert len(owner_rows) == 3

        member_rows = list_readable_knowledge_bases_with_counts(session, member.id)
        assert len(member_rows) == 1
        assert member_rows[0][0].uuid == system_kb.uuid
        assert member_rows[0][1] == 1

    def test_serialize_list_item_exposes_document_count(self, kb_list_session):
        session, owner, _member, private_kb, _system_kb, _empty_kb = kb_list_session
        kb, count = next(
            row for row in list_readable_knowledge_bases_with_counts(session, owner.id)
            if row[0].uuid == private_kb.uuid
        )
        item = serialize_kb_list_item(kb, document_count=count, current_user=owner)
        assert item.document_count == 3
        assert item.can_write is True
        assert "documents" not in item.model_dump()


class TestGetKnowledgeBasesRoute:
    def test_route_returns_list_items_with_document_count(self, kb_list_session):
        session, owner, _member, private_kb, system_kb, empty_kb = kb_list_session

        payload = get_knowledge_bases(db=session, current_user=owner, skip=0, limit=100)

        assert len(payload) == 3
        by_uuid = {item.uuid: item for item in payload}
        assert by_uuid[private_kb.uuid].document_count == 3
        assert by_uuid[system_kb.uuid].document_count == 1
        assert by_uuid[empty_kb.uuid].document_count == 0
        assert "documents" not in by_uuid[private_kb.uuid].model_dump()
