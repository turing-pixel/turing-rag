from typing import Any, List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.security import get_api_key_user
from app.db.session import get_db
from app.models.user import User
from app.models.workflow import WorkflowDefinition, WorkflowRun, WorkflowRunStep
from app.schemas.workflow import (
    WorkflowDefinitionResponse,
    WorkflowRunCreate,
    WorkflowRunResponse,
    WorkflowRunStepResponse,
    WorkflowRunSummaryResponse,
)
from app.services.workflow.engine import stream_workflow_run
from app.services.workflow_resolve import require_run_for_user, require_workflow_for_user
from app.services.workflow_service import start_workflow_run

router = APIRouter()


def _definition_to_response(
    row: WorkflowDefinition,
    *,
    last_run: WorkflowRun | None = None,
) -> WorkflowDefinitionResponse:
    return WorkflowDefinitionResponse(
        uuid=row.uuid,
        template_key=row.template_key,
        name=row.name,
        description=row.description,
        config=row.config or {},
        resolved_steps=row.resolved_steps or [],
        graph=row.graph,
        llm_config_id=row.llm_config_id,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
        last_run_status=last_run.status if last_run else None,
        last_run_at=last_run.created_at if last_run else None,
    )


def _run_to_response(
    run: WorkflowRun,
    workflow: WorkflowDefinition,
    steps: List[WorkflowRunStep],
) -> WorkflowRunResponse:
    return WorkflowRunResponse(
        uuid=run.uuid,
        workflow_uuid=workflow.uuid,
        status=run.status,
        input=run.input or {},
        output=run.output,
        error_message=run.error_message,
        template_key=run.template_key,
        created_at=run.created_at,
        updated_at=run.updated_at,
        steps=[
            WorkflowRunStepResponse(
                step_key=s.step_key,
                step_type=s.step_type,
                status=s.status,
                input=s.input,
                output=s.output,
                citations=s.citations,
                error_message=s.error_message,
                started_at=s.started_at,
                finished_at=s.finished_at,
                duration_ms=s.duration_ms,
            )
            for s in steps
        ],
    )


@router.get("", response_model=List[WorkflowDefinitionResponse])
def list_workflows(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_api_key_user),
) -> Any:
    rows = (
        db.query(WorkflowDefinition)
        .filter(WorkflowDefinition.user_id == current_user.id)
        .order_by(WorkflowDefinition.updated_at.desc())
        .all()
    )
    out: list[WorkflowDefinitionResponse] = []
    for row in rows:
        last_run = (
            db.query(WorkflowRun)
            .filter(WorkflowRun.workflow_id == row.id)
            .order_by(WorkflowRun.created_at.desc())
            .first()
        )
        out.append(_definition_to_response(row, last_run=last_run))
    return out


@router.get("/{workflow_uuid}", response_model=WorkflowDefinitionResponse)
def get_workflow(
    workflow_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_api_key_user),
) -> Any:
    row = require_workflow_for_user(db, workflow_uuid, current_user.id)
    last_run = (
        db.query(WorkflowRun)
        .filter(WorkflowRun.workflow_id == row.id)
        .order_by(WorkflowRun.created_at.desc())
        .first()
    )
    return _definition_to_response(row, last_run=last_run)


@router.get(
    "/{workflow_uuid}/runs",
    response_model=List[WorkflowRunSummaryResponse],
)
def list_workflow_runs(
    workflow_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_api_key_user),
) -> Any:
    workflow = require_workflow_for_user(db, workflow_uuid, current_user.id)
    runs = (
        db.query(WorkflowRun)
        .filter(WorkflowRun.workflow_id == workflow.id)
        .order_by(WorkflowRun.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        WorkflowRunSummaryResponse(
            uuid=r.uuid,
            status=r.status,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in runs
    ]


@router.post("/{workflow_uuid}/runs", response_model=WorkflowRunResponse)
async def create_workflow_run(
    workflow_uuid: str,
    body: WorkflowRunCreate,
    stream: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_api_key_user),
) -> Any:
    workflow = require_workflow_for_user(db, workflow_uuid, current_user.id)
    if stream:
        run = WorkflowRun(
            workflow_id=workflow.id,
            user_id=current_user.id,
            status="pending",
            input=body.input,
            template_key=workflow.template_key,
            definition_snapshot={},
        )
        from app.services.workflow_service import build_definition_snapshot

        run.definition_snapshot = build_definition_snapshot(workflow)
        db.add(run)
        db.commit()
        db.refresh(run)

        return StreamingResponse(
            stream_workflow_run(db, workflow, run),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    try:
        run = await start_workflow_run(db, workflow, current_user.id, body.input)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    steps = (
        db.query(WorkflowRunStep)
        .filter(WorkflowRunStep.run_id == run.id)
        .order_by(WorkflowRunStep.id.asc())
        .all()
    )
    return _run_to_response(run, workflow, steps)


@router.get("/runs/{run_uuid}", response_model=WorkflowRunResponse)
def get_workflow_run(
    run_uuid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_api_key_user),
) -> Any:
    run = require_run_for_user(db, run_uuid, current_user.id)
    workflow = (
        db.query(WorkflowDefinition)
        .filter(
            WorkflowDefinition.id == run.workflow_id,
            WorkflowDefinition.user_id == current_user.id,
        )
        .first()
    )
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    steps = (
        db.query(WorkflowRunStep)
        .filter(WorkflowRunStep.run_id == run.id)
        .order_by(WorkflowRunStep.id.asc())
        .all()
    )
    return _run_to_response(run, workflow, steps)

