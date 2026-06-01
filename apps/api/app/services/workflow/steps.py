"""Step executors for the workflow engine."""

from __future__ import annotations

import ipaddress
import json
from typing import Any
from urllib.parse import urlparse

import httpx
from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy.orm import Session

from app.services.llm.llm_config_service import ResolvedLlmRuntime
from app.services.llm.llm_factory import LLMFactory
from app.services.retrieval_context_service import retrieve_context
from app.services.workflow.interpolation import build_execution_context, render_template


async def execute_retrieve_step(
    db: Session,
    user_id: int,
    step: dict[str, Any],
    run_input: dict[str, Any],
    step_outputs: dict[str, Any],
    knowledge_base_uuids: list[str],
    config: dict[str, Any],
) -> dict[str, Any]:
    ctx = build_execution_context(run_input, step_outputs)
    query_template = step.get("query_template") or step.get("query") or ""
    query = render_template(query_template, ctx)
    top_k = int(config.get("top_k") or step.get("top_k") or 12)
    threshold = config.get("score_threshold")

    result = await retrieve_context(
        db,
        user_id,
        query,
        knowledge_base_uuids,
        top_k=top_k,
        score_threshold=threshold,
    )
    citations = [d.to_dict() for d in result.documents]
    return {
        **result.to_dict(),
        "text": result.context_text,
        "citations": citations,
    }


async def execute_llm_step(
    db: Session,
    user_id: int,
    step: dict[str, Any],
    run_input: dict[str, Any],
    step_outputs: dict[str, Any],
    llm_runtime: ResolvedLlmRuntime,
) -> dict[str, Any]:
    ctx = build_execution_context(run_input, step_outputs)
    prompt = render_template(step.get("prompt") or "", ctx)
    system = step.get("system")
    messages = []
    if system:
        messages.append(SystemMessage(content=render_template(system, ctx)))
    messages.append(HumanMessage(content=prompt))

    llm = LLMFactory.create(
        provider=llm_runtime.provider,
        model=llm_runtime.model,
        api_key=llm_runtime.api_key,
        api_base=llm_runtime.api_base,
    )
    response = await llm.ainvoke(messages)
    text = response.content if hasattr(response, "content") else str(response)
    if not isinstance(text, str):
        text = str(text)
    return {"text": text}


async def execute_condition_step(
    step: dict[str, Any],
    run_input: dict[str, Any],
    step_outputs: dict[str, Any],
) -> dict[str, Any]:
    ctx = build_execution_context(run_input, step_outputs)
    when = step.get("when", "low_confidence")
    halt = False
    message = None

    if when == "low_confidence":
        retrieve_key = step.get("retrieve_step_key", "retrieve_rules")
        retrieve_out = step_outputs.get(retrieve_key) or {}
        if isinstance(retrieve_out, dict) and retrieve_out.get("low_confidence"):
            halt = True
            message = step.get(
                "message",
                "检索置信度较低，请补充知识库资料或调整输入后重试。",
            )
    elif when == "custom":
        field_path = step.get("field", "")
        expected = step.get("equals")
        try:
            from app.services.workflow.interpolation import _resolve_path

            actual = _resolve_path(ctx, field_path)
            halt = actual != expected
        except KeyError:
            halt = True
            message = f"Condition field missing: {field_path}"

    return {"halt": halt, "message": message, "passed": not halt}


def _step_has_text_output(output: Any) -> bool:
    if not isinstance(output, dict):
        return output is not None
    text = output.get("text")
    return text is not None and str(text).strip() != ""


def infer_format_source_key(step_outputs: dict[str, Any]) -> str | None:
    """Pick the latest prior step that produced non-empty text output."""
    for key in reversed(list(step_outputs.keys())):
        if _step_has_text_output(step_outputs.get(key)):
            return key
    return None


def resolve_format_template(step: dict[str, Any], step_outputs: dict[str, Any]) -> str:
    template = (step.get("template") or "").strip()
    source_key = (step.get("source_key") or "").strip()

    if template:
        return template

    if source_key:
        return f"{{{{steps.{source_key}.text}}}}"

    inferred = infer_format_source_key(step_outputs)
    if inferred:
        return f"{{{{steps.{inferred}.text}}}}"

    raise ValueError(
        "Format step requires a non-empty template, source_key, "
        "or a prior step with text output."
    )


async def execute_format_step(
    step: dict[str, Any],
    run_input: dict[str, Any],
    step_outputs: dict[str, Any],
) -> dict[str, Any]:
    ctx = build_execution_context(run_input, step_outputs)
    fmt = step.get("format", "markdown")
    template = resolve_format_template(step, step_outputs)
    text = render_template(template, ctx) if "{{" in template else template
    return {"format": fmt, "text": text}


def _validate_http_url(url: str) -> None:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("HTTP step url must use http or https")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError("HTTP step url is invalid")
    blocked_hosts = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
    if host in blocked_hosts or host.endswith(".localhost"):
        raise ValueError("HTTP step url targets a blocked host")
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return
    if addr.is_private or addr.is_loopback or addr.is_link_local:
        raise ValueError("HTTP step url targets a private or loopback address")


def _render_http_headers(
    step: dict[str, Any], ctx: dict[str, Any]
) -> dict[str, str]:
    raw = step.get("headers")
    if not raw:
        return {}
    if isinstance(raw, dict):
        items = raw.items()
    elif isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("HTTP step headers must be valid JSON") from exc
        if not isinstance(parsed, dict):
            raise ValueError("HTTP step headers must be a JSON object")
        items = parsed.items()
    else:
        raise ValueError("HTTP step headers must be an object or JSON string")

    headers: dict[str, str] = {}
    for key, value in items:
        rendered = render_template(str(value), ctx) if "{{" in str(value) else str(value)
        headers[str(key)] = rendered
    return headers


async def execute_transform_step(
    step: dict[str, Any],
    run_input: dict[str, Any],
    step_outputs: dict[str, Any],
) -> dict[str, Any]:
    ctx = build_execution_context(run_input, step_outputs)
    template = (step.get("template") or "").strip()
    if not template:
        raise ValueError("Transform step requires a non-empty template")
    text = render_template(template, ctx) if "{{" in template else template
    result: dict[str, Any] = {"text": text}
    if step.get("parse_json"):
        try:
            result["json"] = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError("Transform step output is not valid JSON") from exc
    return result


async def execute_http_step(
    step: dict[str, Any],
    run_input: dict[str, Any],
    step_outputs: dict[str, Any],
) -> dict[str, Any]:
    ctx = build_execution_context(run_input, step_outputs)
    url_raw = step.get("url") or step.get("url_template") or ""
    url = render_template(str(url_raw), ctx) if "{{" in str(url_raw) else str(url_raw)
    url = url.strip()
    if not url:
        raise ValueError("HTTP step requires url")
    _validate_http_url(url)

    method = str(step.get("method") or "POST").upper()
    allowed_methods = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"}
    if method not in allowed_methods:
        raise ValueError(f"HTTP step method not supported: {method}")

    timeout = float(step.get("timeout") or step.get("timeout_seconds") or 15)
    headers = _render_http_headers(step, ctx)

    content: str | None = None
    body_template = step.get("body") or step.get("body_template")
    if body_template and method not in ("GET", "HEAD"):
        content = (
            render_template(str(body_template), ctx)
            if "{{" in str(body_template)
            else str(body_template)
        )

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        response = await client.request(
            method,
            url,
            headers=headers or None,
            content=content,
        )

    result: dict[str, Any] = {
        "status_code": response.status_code,
        "text": response.text,
        "ok": response.is_success,
    }
    try:
        result["json"] = response.json()
    except Exception:
        result["json"] = None

    if not response.is_success and not step.get("ignore_errors"):
        raise ValueError(
            f"HTTP request failed with status {response.status_code}: {response.text[:500]}"
        )
    return result


async def execute_step(
    db: Session,
    user_id: int,
    step: dict[str, Any],
    run_input: dict[str, Any],
    step_outputs: dict[str, Any],
    *,
    knowledge_base_uuids: list[str],
    config: dict[str, Any],
    llm_runtime: ResolvedLlmRuntime,
) -> dict[str, Any]:
    step_type = step.get("type")
    if step_type == "retrieve":
        return await execute_retrieve_step(
            db,
            user_id,
            step,
            run_input,
            step_outputs,
            knowledge_base_uuids,
            config,
        )
    if step_type == "llm":
        return await execute_llm_step(
            db, user_id, step, run_input, step_outputs, llm_runtime
        )
    if step_type == "condition":
        return await execute_condition_step(step, run_input, step_outputs)
    if step_type == "format":
        return await execute_format_step(step, run_input, step_outputs)
    if step_type == "transform":
        return await execute_transform_step(step, run_input, step_outputs)
    if step_type == "http":
        return await execute_http_step(step, run_input, step_outputs)
    raise ValueError(f"Unsupported step type: {step_type}")
