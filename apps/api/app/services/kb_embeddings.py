"""Embedding helpers for knowledge-base retrieval (per-KB owner)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeBase
from app.services.embedding.embedding_config_service import (
    create_user_embeddings,
    create_user_embeddings_with_runtime,
    embedding_runtime_cache_key,
)
from app.services.kb_access import embedding_owner_user_id


def create_embeddings_for_kb(db: Session, kb: KnowledgeBase):
    return create_user_embeddings(db, embedding_owner_user_id(kb))


def create_embeddings_with_runtime_for_kb(db: Session, kb: KnowledgeBase):
    embeddings, runtime = create_user_embeddings_with_runtime(
        db, embedding_owner_user_id(kb)
    )
    return embeddings, runtime, embedding_runtime_cache_key(runtime)
