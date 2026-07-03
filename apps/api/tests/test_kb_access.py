"""Knowledge base system / access helpers."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.knowledge import KnowledgeBase
from app.models.user import User
from app.services.kb_access import (
    can_read_kb,
    can_write_kb,
    embedding_owner_user_id,
    list_readable_knowledge_bases,
)


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    User.__table__.create(bind=engine, checkfirst=True)
    KnowledgeBase.__table__.create(bind=engine, checkfirst=True)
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

    private_kb = KnowledgeBase(
        name="Private",
        user_id=owner.id,
        is_system=False,
    )
    system_kb = KnowledgeBase(
        name="System",
        user_id=owner.id,
        is_system=True,
    )
    session.add_all([private_kb, system_kb])
    session.commit()
    yield session, owner, member, private_kb, system_kb
    session.close()


class TestKbAccess:
    def test_member_can_read_system_kb(self, db_session):
        _session, _owner, member, _private, system_kb = db_session
        assert can_read_kb(system_kb, member.id) is True

    def test_member_cannot_read_others_private_kb(self, db_session):
        session, _owner, member, private_kb, system_kb = db_session
        assert can_read_kb(private_kb, member.id) is False
        listed = list_readable_knowledge_bases(session, member.id)
        assert len(listed) == 1
        assert listed[0].uuid == system_kb.uuid

    def test_member_cannot_write_system_kb(self, db_session):
        _session, _owner, member, _private, system_kb = db_session
        assert can_write_kb(system_kb, member) is False

    def test_superuser_can_write_system_kb(self, db_session):
        session, owner, member, _private, system_kb = db_session
        assert can_write_kb(system_kb, owner) is True

    def test_embedding_owner_is_kb_owner(self, db_session):
        _session, owner, _member, _private, system_kb = db_session
        assert embedding_owner_user_id(system_kb) == owner.id
