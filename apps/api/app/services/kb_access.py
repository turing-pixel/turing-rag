"""Knowledge base read/write access and embedding ownership."""

from __future__ import annotations

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.knowledge import Document, KnowledgeBase
from app.models.user import User


def kb_readable_clause(user_id: int):
    """SQLAlchemy filter: user owns the KB or it is a site-wide system KB."""
    return or_(
        KnowledgeBase.user_id == user_id,
        KnowledgeBase.is_system.is_(True),
    )


def can_read_kb(kb: KnowledgeBase, user_id: int) -> bool:
    return kb.user_id == user_id or bool(kb.is_system)


def can_write_kb(kb: KnowledgeBase, user: User) -> bool:
    if kb.is_system:
        return bool(user.is_superuser)
    return kb.user_id == user.id


def embedding_owner_user_id(kb: KnowledgeBase) -> int:
    """Vectors are always indexed with the KB owner's embedding configuration."""
    return kb.user_id


def list_readable_knowledge_bases(
    db: Session,
    user_id: int,
    *,
    skip: int = 0,
    limit: int = 100,
) -> list[KnowledgeBase]:
    return (
        db.query(KnowledgeBase)
        .filter(kb_readable_clause(user_id))
        .order_by(KnowledgeBase.is_system.desc(), KnowledgeBase.updated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def list_readable_knowledge_bases_with_counts(
    db: Session,
    user_id: int,
    *,
    skip: int = 0,
    limit: int = 100,
) -> list[tuple[KnowledgeBase, int]]:
    """Single query: readable KBs with per-KB document counts (no document rows loaded)."""
    document_counts = (
        db.query(
            Document.knowledge_base_id.label("kb_id"),
            func.count(Document.id).label("document_count"),
        )
        .group_by(Document.knowledge_base_id)
        .subquery()
    )
    rows = (
        db.query(
            KnowledgeBase,
            func.coalesce(document_counts.c.document_count, 0).label("document_count"),
        )
        .outerjoin(document_counts, KnowledgeBase.id == document_counts.c.kb_id)
        .filter(kb_readable_clause(user_id))
        .order_by(KnowledgeBase.is_system.desc(), KnowledgeBase.updated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [(kb, int(count)) for kb, count in rows]
