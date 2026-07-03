"""Resolve knowledge base uuid to ORM rows."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.uuid_utils import normalize_uuid
from app.models.knowledge import KnowledgeBase
from app.models.user import User
from app.services.kb_access import can_read_kb, can_write_kb, kb_readable_clause


def get_kb_for_user(
    db: Session,
    kb_uuid: str,
    user_id: int,
) -> KnowledgeBase | None:
    parsed = normalize_uuid(kb_uuid)
    if not parsed:
        return None
    return (
        db.query(KnowledgeBase)
        .filter(KnowledgeBase.uuid == parsed, kb_readable_clause(user_id))
        .first()
    )


def require_kb_for_user(db: Session, kb_uuid: str, user_id: int) -> KnowledgeBase:
    kb = get_kb_for_user(db, kb_uuid, user_id)
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    return kb


def require_kb_write_access(
    db: Session, kb_uuid: str, user: User
) -> KnowledgeBase:
    kb = require_kb_for_user(db, kb_uuid, user.id)
    if not can_write_kb(kb, user):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to modify this knowledge base",
        )
    return kb


def assert_can_create_system_kb(user: User, is_system: bool) -> None:
    if is_system and not user.is_superuser:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can create system knowledge bases",
        )
