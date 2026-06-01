from fastapi import APIRouter

from app.api.openapi import knowledge
from app.api.openapi import workflows

router = APIRouter()
router.include_router(knowledge.router, prefix="/knowledge", tags=["knowledge"]) 
router.include_router(workflows.router, prefix="/workflows", tags=["workflows"])