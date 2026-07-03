from app.constants.kb_icon_colors import normalize_kb_icon_color
from app.constants.kb_icons import normalize_kb_icon
from app.models.user import User
from app.schemas.knowledge import (
    KnowledgeBaseDetailResponse,
    KnowledgeBaseListItem,
    KnowledgeBaseResponse,
)
from app.services.kb_access import can_write_kb


def serialize_kb_detail_response(
    kb,
    *,
    document_count: int,
    current_user: User | None = None,
) -> KnowledgeBaseDetailResponse:
    return KnowledgeBaseDetailResponse(
        **serialize_kb_list_item(
            kb, document_count=document_count, current_user=current_user
        ).model_dump()
    )


def serialize_kb_list_item(
    kb,
    *,
    document_count: int,
    current_user: User | None = None,
) -> KnowledgeBaseListItem:
    can_write = True
    if current_user is not None:
        can_write = can_write_kb(kb, current_user)
    elif getattr(kb, "is_system", False):
        can_write = False

    return KnowledgeBaseListItem(
        uuid=kb.uuid,
        name=kb.name,
        description=kb.description,
        icon=normalize_kb_icon(getattr(kb, "icon", None)),
        icon_color=normalize_kb_icon_color(getattr(kb, "icon_color", None)),
        is_system=bool(getattr(kb, "is_system", False)),
        can_write=can_write,
        created_at=kb.created_at,
        updated_at=kb.updated_at,
        document_count=max(0, int(document_count)),
    )


def serialize_kb_response(kb, *, current_user: User | None = None) -> KnowledgeBaseResponse:
    can_write = True
    if current_user is not None:
        can_write = can_write_kb(kb, current_user)
    elif getattr(kb, "is_system", False):
        can_write = False

    return KnowledgeBaseResponse(
        uuid=kb.uuid,
        name=kb.name,
        description=kb.description,
        icon=normalize_kb_icon(getattr(kb, "icon", None)),
        icon_color=normalize_kb_icon_color(getattr(kb, "icon_color", None)),
        is_system=bool(getattr(kb, "is_system", False)),
        can_write=can_write,
        created_at=kb.created_at,
        updated_at=kb.updated_at,
        documents=[],
    )
