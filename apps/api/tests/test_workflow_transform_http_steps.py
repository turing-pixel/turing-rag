import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.workflow.steps import (
    _validate_http_url,
    execute_http_step,
    execute_transform_step,
)


def test_execute_transform_step_renders_template():
    step = {
        "key": "merge",
        "template": "Q: {{input.question}}\nA: {{steps.draft.text}}",
    }
    result = asyncio.run(
        execute_transform_step(
            step,
            {"question": "hello"},
            {"draft": {"text": "world"}},
        )
    )
    assert result["text"] == "Q: hello\nA: world"


def test_execute_transform_step_parse_json():
    step = {
        "key": "payload",
        "template": '{"id": "{{input.id}}"}',
        "parse_json": True,
    }
    result = asyncio.run(execute_transform_step(step, {"id": "42"}, {}))
    assert result["json"] == {"id": "42"}


def test_execute_transform_step_requires_template():
    with pytest.raises(ValueError, match="template"):
        asyncio.run(execute_transform_step({"key": "t"}, {}, {}))


def test_validate_http_url_blocks_localhost():
    with pytest.raises(ValueError, match="blocked"):
        _validate_http_url("http://127.0.0.1/hook")


def _mock_http_response(*, status_code: int, text: str, json_data=None):
    response = MagicMock()
    response.status_code = status_code
    response.is_success = 200 <= status_code < 300
    response.text = text
    if json_data is not None:
        response.json.return_value = json_data
    else:
        response.json.side_effect = ValueError("not json")
    return response


def test_execute_http_step_posts_json():
    mock_response = _mock_http_response(
        status_code=200,
        text='{"ok": true}',
        json_data={"ok": True},
    )
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    step = {
        "key": "notify",
        "url": "https://api.example.com/hook",
        "method": "POST",
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"msg": "{{input.text}}"}),
    }

    with patch(
        "app.services.workflow.steps.httpx.AsyncClient",
        return_value=mock_client,
    ):
        result = asyncio.run(execute_http_step(step, {"text": "hi"}, {}))

    assert result["status_code"] == 200
    assert result["json"] == {"ok": True}
    assert result["ok"] is True
    mock_client.request.assert_awaited_once()


def test_execute_http_step_raises_on_error_status():
    mock_response = _mock_http_response(status_code=500, text="error")
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    step = {
        "key": "fetch",
        "url": "https://api.example.com/fail",
        "method": "GET",
    }

    with patch(
        "app.services.workflow.steps.httpx.AsyncClient",
        return_value=mock_client,
    ):
        with pytest.raises(ValueError, match="500"):
            asyncio.run(execute_http_step(step, {}, {}))


def test_execute_http_step_ignore_errors():
    mock_response = _mock_http_response(status_code=404, text="not found")
    mock_client = AsyncMock()
    mock_client.request = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    step = {
        "key": "fetch",
        "url": "https://api.example.com/fail",
        "method": "GET",
        "ignore_errors": True,
    }

    with patch(
        "app.services.workflow.steps.httpx.AsyncClient",
        return_value=mock_client,
    ):
        result = asyncio.run(execute_http_step(step, {}, {}))

    assert result["status_code"] == 404
    assert result["ok"] is False
