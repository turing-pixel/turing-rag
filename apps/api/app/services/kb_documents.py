"""Paginated document listing for a knowledge base."""

from __future__ import annotations

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.models.knowledge import Document, ProcessingTask
from app.schemas.knowledge import (
    DocumentListItem,
    DocumentListPage,
    ProcessingTaskSummary,
)


def _document_name_filter(query, search_query: str | None):
    normalized = (search_query or "").strip()
    if not normalized:
        return query
    pattern = f"%{normalized}%"
    return query.filter(Document.file_name.ilike(pattern))


def count_kb_documents(
    db: Session,
    knowledge_base_id: int,
    *,
    search_query: str | None = None,
) -> int:
    query = db.query(Document).filter(Document.knowledge_base_id == knowledge_base_id)
    query = _document_name_filter(query, search_query)
    return query.count()


def list_kb_documents(
    db: Session,
    knowledge_base_id: int,
    kb_uuid: str,
    *,
    skip: int = 0,
    limit: int = 50,
    search_query: str | None = None,
) -> DocumentListPage:
    base_query = db.query(Document).filter(
        Document.knowledge_base_id == knowledge_base_id
    )
    base_query = _document_name_filter(base_query, search_query)
    total = base_query.count()
    documents = (
        base_query.order_by(Document.created_at.desc(), Document.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    latest_tasks_by_document_id = _latest_tasks_for_documents(
        db, [doc.id for doc in documents], kb_uuid
    )

    items = [
        DocumentListItem(
            id=doc.id,
            file_name=doc.file_name,
            file_size=doc.file_size,
            content_type=doc.content_type,
            knowledge_base_uuid=kb_uuid,
            created_at=doc.created_at,
            updated_at=doc.updated_at,
            latest_task=latest_tasks_by_document_id.get(doc.id),
        )
        for doc in documents
    ]

    return DocumentListPage(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


def _latest_tasks_for_documents(
    db: Session,
    document_ids: list[int],
    kb_uuid: str,
) -> dict[int, ProcessingTaskSummary]:
    if not document_ids:
        return {}

    latest_ids = (
        db.query(
            ProcessingTask.document_id,
            func.max(ProcessingTask.id).label("task_id"),
        )
        .filter(ProcessingTask.document_id.in_(document_ids))
        .group_by(ProcessingTask.document_id)
        .subquery()
    )
    tasks = (
        db.query(ProcessingTask)
        .join(
            latest_ids,
            and_(
                ProcessingTask.document_id == latest_ids.c.document_id,
                ProcessingTask.id == latest_ids.c.task_id,
            ),
        )
        .all()
    )

    result: dict[int, ProcessingTaskSummary] = {}
    for task in tasks:
        if task.document_id is None:
            continue
        result[task.document_id] = ProcessingTaskSummary(
            id=task.id,
            document_id=task.document_id,
            knowledge_base_uuid=kb_uuid,
            status=task.status,
            progress=task.progress or 0,
            progress_message=task.progress_message,
            error_message=task.error_message,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )
    return result
