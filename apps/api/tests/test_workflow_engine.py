from app.services.workflow.engine import resolve_execution_steps
from app.services.workflow.templates.registry import (
    CONTRACT_REVIEW_STEPS,
    _linear_graph,
)


def test_resolve_execution_steps_merges_resolved_steps_into_default_graph():
    graph = _linear_graph(CONTRACT_REVIEW_STEPS)

    steps = resolve_execution_steps(CONTRACT_REVIEW_STEPS, graph)

    assert [step["key"] for step in steps] == [
        "extract_summary",
        "retrieve_rules",
        "check_retrieval",
        "risk_review",
        "format_report",
    ]
    assert steps[0]["prompt"]
    assert steps[1]["query_template"]
    assert steps[4]["template"]


def test_resolve_execution_steps_prefers_graph_step_definitions():
    graph = _linear_graph(CONTRACT_REVIEW_STEPS)
    graph["stepDefinitions"] = {
        "extract_summary": {
            "key": "extract_summary",
            "type": "llm",
            "prompt": "custom prompt",
        }
    }

    steps = resolve_execution_steps(CONTRACT_REVIEW_STEPS, graph)

    assert steps[0]["prompt"] == "custom prompt"
    assert steps[1]["query_template"]


def test_resolve_execution_steps_falls_back_to_resolved_steps_without_graph():
    steps = resolve_execution_steps(CONTRACT_REVIEW_STEPS, None)

    assert steps == CONTRACT_REVIEW_STEPS
