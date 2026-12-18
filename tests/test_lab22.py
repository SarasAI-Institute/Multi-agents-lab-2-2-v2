"""
Lab 2.2 — Test Suite
=====================

Black-box behavioural tests for the Coder Agent.
All LLM calls are mocked — no API key or network access required.
File system writes in _run_react_loop are also intercepted where needed.

Run with:
    pytest tests/test_lab22.py -v

Test categories
---------------
1. _run_react_loop — done signal, tool dispatch, loop exhaustion,
                     exception safety, artifact schema
2. coder_node      — state outputs, self-loop routing, progress log,
                     index advancement, error path
3. graph           — end-to-end single task, two-task self-loop,
                     error propagation
"""

import json
import pytest
from unittest.mock import MagicMock, patch, call

from fixtures import SAMPLE_TASKS, SAMPLE_TECH_SPEC


# ─────────────────────────────────────────────────────────────────────────────
# Mock builders
# ─────────────────────────────────────────────────────────────────────────────

def _chat_response(content: str | None = None, tool_calls=None) -> MagicMock:
    """Return a minimal mock openai ChatCompletion response."""
    msg = MagicMock()
    msg.content = content
    msg.tool_calls = tool_calls or []
    choice = MagicMock()
    choice.message = msg
    resp = MagicMock()
    resp.choices = [choice]
    return resp


def _tool_call(name: str, arguments: dict, call_id: str = "call_001") -> MagicMock:
    """Return a minimal mock tool_call object."""
    fn = MagicMock()
    fn.name = name
    fn.arguments = json.dumps(arguments)
    tc = MagicMock()
    tc.id = call_id
    tc.function = fn
    return tc


# ── Standard mock responses ───────────────────────────────────────────────────

DONE_JSON = json.dumps({
    "done": True,
    "file_path": "src/app.py",
    "explanation": "Created Flask app with /health endpoint.",
    "tests_suggested": [
        "Test that GET /health returns 200",
        "Test that response JSON contains 'status' key",
    ],
})

WRITE_TOOL_CALL = _tool_call(
    "write_file",
    {"path": "src/app.py", "content": "from flask import Flask\napp = Flask(__name__)\n"},
    call_id="call_write_001",
)

EXEC_TOOL_CALL = _tool_call(
    "exec_python",
    {"code": "print('hello')"},
    call_id="call_exec_001",
)


# ─────────────────────────────────────────────────────────────────────────────
# Shared state fixtures
# ─────────────────────────────────────────────────────────────────────────────

def _base_state(**overrides) -> dict:
    state = {
        "user_requirement": "Build a Flask REST API.",
        "tech_spec": SAMPLE_TECH_SPEC,
        "tasks": SAMPLE_TASKS,
        "work_in_progress": [],
        "routing": "",
        "error": "",
        "artifacts": [],
        "current_task_index": 0,
    }
    state.update(overrides)
    return state


def _single_task_state() -> dict:
    """State with one task — Coder should set routing='done' after it."""
    return _base_state(tasks=SAMPLE_TASKS[:1])


def _two_task_state() -> dict:
    """State with two tasks — Coder should loop once then exit."""
    return _base_state(tasks=SAMPLE_TASKS)


# ─────────────────────────────────────────────────────────────────────────────
# 1. _run_react_loop
# ─────────────────────────────────────────────────────────────────────────────

class TestRunReactLoop:

    def test_raises_not_implemented_before_student_code(self):
        from agents.coder_agent import _run_react_loop
        try:
            _run_react_loop(SAMPLE_TASKS[0])
        except NotImplementedError:
            pytest.skip("_run_react_loop not yet implemented")

    # ── Done signal on first response ─────────────────────────────────────────

    @patch("agents.coder_agent.get_llm_client")
    def test_returns_code_artifact_on_done_signal(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert isinstance(result, dict), "Must return a dict"

    @patch("agents.coder_agent.get_llm_client")
    def test_artifact_has_all_required_fields(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        for field in ("task_id", "file_path", "code", "explanation",
                      "tests_suggested", "status"):
            assert field in result, f"CodeArtifact missing field '{field}'"

    @patch("agents.coder_agent.get_llm_client")
    def test_artifact_status_complete_on_done_signal(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert result["status"] == "complete", (
            f"Expected status='complete', got '{result['status']}'"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_artifact_task_id_matches_task(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert result["task_id"] == SAMPLE_TASKS[0]["task_id"], (
            f"task_id must match the input task, got '{result['task_id']}'"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_artifact_tests_suggested_is_list(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert isinstance(result["tests_suggested"], list), (
            "tests_suggested must be a list"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_strips_markdown_fences_from_done_json(self, mock_client):
        """LLM sometimes wraps the done JSON in code fences — must be stripped."""
        fenced_done = f"```json\n{DONE_JSON}\n```"
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(fenced_done)
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert result["status"] == "complete", (
            "Markdown fences must be stripped before parsing the done signal"
        )

    # ── Tool call handling ────────────────────────────────────────────────────

    @patch("agents.coder_agent.dispatch_tool")
    @patch("agents.coder_agent.get_llm_client")
    def test_tool_call_is_dispatched(self, mock_client, mock_dispatch):
        """When LLM returns a tool call, dispatch_tool must be called."""
        mock_client.return_value.chat.completions.create.side_effect = [
            _chat_response(tool_calls=[WRITE_TOOL_CALL]),
            _chat_response(DONE_JSON),
        ]
        mock_dispatch.return_value = {"success": True, "lines_written": 3, "error": ""}
        from agents.coder_agent import _run_react_loop
        _run_react_loop(SAMPLE_TASKS[0])
        mock_dispatch.assert_called_once_with(
            "write_file",
            {"path": "src/app.py",
             "content": "from flask import Flask\napp = Flask(__name__)\n"},
        )

    @patch("agents.coder_agent.dispatch_tool")
    @patch("agents.coder_agent.get_llm_client")
    def test_multiple_tool_calls_all_dispatched(self, mock_client, mock_dispatch):
        """Multiple tool calls in one response must each be dispatched."""
        mock_client.return_value.chat.completions.create.side_effect = [
            _chat_response(tool_calls=[WRITE_TOOL_CALL, EXEC_TOOL_CALL]),
            _chat_response(DONE_JSON),
        ]
        mock_dispatch.return_value = {"success": True, "error": ""}
        from agents.coder_agent import _run_react_loop
        _run_react_loop(SAMPLE_TASKS[0])
        assert mock_dispatch.call_count == 2, (
            f"Both tool calls must be dispatched, got {mock_dispatch.call_count}"
        )

    @patch("agents.coder_agent.dispatch_tool")
    @patch("agents.coder_agent.get_llm_client")
    def test_tool_result_appended_to_messages(self, mock_client, mock_dispatch):
        """After a tool call, the result must be appended as a 'tool' role message."""
        call_count = 0

        def side_effect(**kwargs):
            nonlocal call_count
            call_count += 1
            messages = kwargs.get("messages", [])
            if call_count == 1:
                return _chat_response(tool_calls=[WRITE_TOOL_CALL])
            # On the second call, verify a tool-role message was appended
            tool_messages = [m for m in messages
                             if isinstance(m, dict) and m.get("role") == "tool"]
            assert len(tool_messages) >= 1, (
                "A 'tool' role message must be appended after dispatching a tool call"
            )
            return _chat_response(DONE_JSON)

        mock_client.return_value.chat.completions.create.side_effect = side_effect
        mock_dispatch.return_value = {"success": True, "lines_written": 3, "error": ""}
        from agents.coder_agent import _run_react_loop
        _run_react_loop(SAMPLE_TASKS[0])

    # ── Loop exhaustion ───────────────────────────────────────────────────────

    @patch("agents.coder_agent.get_llm_client")
    def test_loop_exhaustion_returns_failed_artifact(self, mock_client):
        """If MAX_REACT_ITERATIONS pass without a done signal, return failed."""
        # Always return non-done plain text — never a tool call or done JSON
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response("I am still thinking about the implementation.")
        )
        from agents.coder_agent import _run_react_loop, MAX_REACT_ITERATIONS
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert result["status"] == "failed", (
            "Loop exhaustion must produce a failed artifact"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_loop_exhaustion_does_not_exceed_max_iterations(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response("Still thinking.")
        )
        from agents.coder_agent import _run_react_loop, MAX_REACT_ITERATIONS
        _run_react_loop(SAMPLE_TASKS[0])
        actual = mock_client.return_value.chat.completions.create.call_count
        assert actual <= MAX_REACT_ITERATIONS, (
            f"Loop must stop at MAX_REACT_ITERATIONS ({MAX_REACT_ITERATIONS}), "
            f"but made {actual} calls"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_loop_exhaustion_artifact_has_correct_task_id(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response("Still thinking.")
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert result["task_id"] == SAMPLE_TASKS[0]["task_id"]

    # ── Exception safety ──────────────────────────────────────────────────────

    @patch("agents.coder_agent.get_llm_client")
    def test_api_exception_returns_failed_artifact(self, mock_client):
        mock_client.return_value.chat.completions.create.side_effect = (
            Exception("Simulated network error")
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert result["status"] == "failed", (
            "An API exception must produce a failed artifact, not raise"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_api_exception_explanation_contains_error_message(self, mock_client):
        mock_client.return_value.chat.completions.create.side_effect = (
            Exception("Simulated network error")
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert "Simulated network error" in result["explanation"], (
            "The exception message must appear in the failed artifact's explanation"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_exception_artifact_has_all_fields(self, mock_client):
        mock_client.return_value.chat.completions.create.side_effect = (
            Exception("Boom")
        )
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        for field in ("task_id", "file_path", "code", "explanation",
                      "tests_suggested", "status"):
            assert field in result, f"Failed artifact missing field '{field}'"

    # ── Non-done plain text is treated as reasoning ───────────────────────────

    @patch("agents.coder_agent.dispatch_tool")
    @patch("agents.coder_agent.get_llm_client")
    def test_non_done_plain_text_continues_loop(self, mock_client, mock_dispatch):
        """A plain-text response without 'done' should not terminate the loop."""
        mock_client.return_value.chat.completions.create.side_effect = [
            _chat_response("Let me think about this..."),   # reasoning — continue
            _chat_response(DONE_JSON),                      # done — exit
        ]
        from agents.coder_agent import _run_react_loop
        result = _run_react_loop(SAMPLE_TASKS[0])
        assert result["status"] == "complete", (
            "A reasoning message before the done signal must not terminate the loop"
        )
        assert mock_client.return_value.chat.completions.create.call_count == 2


# ─────────────────────────────────────────────────────────────────────────────
# 2. coder_node
# ─────────────────────────────────────────────────────────────────────────────

class TestCoderNode:

    def test_raises_not_implemented_before_student_code(self):
        from agents.coder_agent import coder_node
        try:
            coder_node(_single_task_state())
        except NotImplementedError:
            pytest.skip("coder_node not yet implemented")

    # ── Return shape ──────────────────────────────────────────────────────────

    @patch("agents.coder_agent.get_llm_client")
    def test_returns_dict(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        result = coder_node(_single_task_state())
        assert isinstance(result, dict), (
            f"coder_node must return a dict, got {type(result).__name__}"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_artifacts_is_single_item_list(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        result = coder_node(_single_task_state())
        assert isinstance(result.get("artifacts"), list), (
            "'artifacts' must be a list"
        )
        assert len(result["artifacts"]) == 1, (
            f"coder_node must return exactly one artifact per call, "
            f"got {len(result['artifacts'])}"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_work_in_progress_is_two_item_list(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        result = coder_node(_single_task_state())
        wip = result.get("work_in_progress", [])
        assert isinstance(wip, list), (
            f"'work_in_progress' must be a list, got {type(wip).__name__}"
        )
        assert len(wip) == 2, (
            f"coder_node must produce exactly 2 progress log entries, got {len(wip)}"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_work_in_progress_entries_are_strings(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        result = coder_node(_single_task_state())
        for i, entry in enumerate(result.get("work_in_progress", [])):
            assert isinstance(entry, str), (
                f"work_in_progress[{i}] must be a str, got {type(entry).__name__}"
            )

    # ── Index advancement ─────────────────────────────────────────────────────

    @patch("agents.coder_agent.get_llm_client")
    def test_current_task_index_incremented(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        state = _two_task_state()
        result = coder_node(state)
        assert result["current_task_index"] == 1, (
            "After completing task at index 0, current_task_index must be 1"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_index_incremented_from_nonzero_start(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        state = _two_task_state()
        state["current_task_index"] = 1   # already on task 2
        result = coder_node(state)
        assert result["current_task_index"] == 2

    # ── Routing ───────────────────────────────────────────────────────────────

    @patch("agents.coder_agent.get_llm_client")
    def test_routing_coder_when_more_tasks_remain(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        state = _two_task_state()   # two tasks; index starts at 0
        result = coder_node(state)
        assert result["routing"] == "coder", (
            "Must set routing='coder' when more tasks remain after this one"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_routing_done_after_last_task(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        state = _single_task_state()   # one task only
        result = coder_node(state)
        assert result["routing"] == "done", (
            "Must set routing='done' after completing the last task"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_routing_done_when_on_last_task_of_two(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        state = _two_task_state()
        state["current_task_index"] = 1   # on the second (last) task
        result = coder_node(state)
        assert result["routing"] == "done"

    # ── Correct task executed ─────────────────────────────────────────────────

    @patch("agents.coder_agent._run_react_loop")
    def test_executes_task_at_current_index(self, mock_loop):
        mock_loop.return_value = {
            "task_id": "task_2",
            "file_path": "src/items.py",
            "code": "ITEMS = []",
            "explanation": "Items list.",
            "tests_suggested": [],
            "status": "complete",
        }
        from agents.coder_agent import coder_node
        state = _two_task_state()
        state["current_task_index"] = 1   # should execute task_2, not task_1
        coder_node(state)
        called_with = mock_loop.call_args[0][0]
        assert called_with["task_id"] == "task_2", (
            f"Must execute the task at current_task_index=1 (task_2), "
            f"but executed '{called_with['task_id']}'"
        )

    # ── Error cleared on success ──────────────────────────────────────────────

    @patch("agents.coder_agent.get_llm_client")
    def test_error_empty_on_success(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from agents.coder_agent import coder_node
        result = coder_node(_single_task_state())
        assert result.get("error") == "", (
            f"'error' must be '' on success, got '{result.get('error')}'"
        )

    # ── Failed artifact still appended ───────────────────────────────────────

    @patch("agents.coder_agent.get_llm_client")
    def test_failed_artifact_still_appended(self, mock_client):
        """A failed ReACT loop still produces an artifact — it's a valid record."""
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response("Still thinking...")
        )
        from agents.coder_agent import coder_node
        result = coder_node(_single_task_state())
        assert len(result.get("artifacts", [])) == 1, (
            "Even a failed task must produce one artifact entry"
        )
        assert result["artifacts"][0]["status"] == "failed"

    # ── Fatal error path ──────────────────────────────────────────────────────

    def test_index_out_of_range_returns_error_dict(self):
        from agents.coder_agent import coder_node
        state = _single_task_state()
        state["current_task_index"] = 99   # far beyond tasks list
        result = coder_node(state)
        assert result.get("error"), (
            "An index-out-of-range must set a non-empty 'error' field"
        )
        assert result.get("routing") == "done", (
            "Fatal error must set routing='done'"
        )
        assert result.get("artifacts") == [], (
            "Fatal error must return empty artifacts list"
        )

    def test_fatal_error_work_in_progress_is_list(self):
        from agents.coder_agent import coder_node
        state = _single_task_state()
        state["current_task_index"] = 99
        result = coder_node(state)
        wip = result.get("work_in_progress")
        assert isinstance(wip, list), (
            "work_in_progress must be a list even on the fatal error path"
        )


# ─────────────────────────────────────────────────────────────────────────────
# 3. Graph end-to-end
# ─────────────────────────────────────────────────────────────────────────────

class TestGraphEndToEnd:

    def test_raises_not_implemented_before_student_code(self):
        from orchestration.graph import graph
        try:
            graph.invoke(_single_task_state())
        except NotImplementedError:
            pytest.skip("coder_node not yet implemented")

    @patch("agents.coder_agent.get_llm_client")
    def test_single_task_produces_one_artifact(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from orchestration.graph import graph
        final = graph.invoke(_single_task_state())
        assert len(final.get("artifacts", [])) == 1, (
            "Single-task graph must produce exactly one artifact"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_single_task_no_error(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from orchestration.graph import graph
        final = graph.invoke(_single_task_state())
        assert not final.get("error"), (
            f"Single-task graph must finish with no error, got: '{final.get('error')}'"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_two_tasks_produce_two_artifacts(self, mock_client):
        """The self-loop must fire twice for a two-task list."""
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from orchestration.graph import graph
        final = graph.invoke(_two_task_state())
        assert len(final.get("artifacts", [])) == 2, (
            f"Two-task graph must produce 2 artifacts, "
            f"got {len(final.get('artifacts', []))}"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_two_tasks_work_in_progress_has_four_entries(self, mock_client):
        """2 tasks × 2 log entries each = 4 total work_in_progress entries."""
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from orchestration.graph import graph
        final = graph.invoke(_two_task_state())
        wip = final.get("work_in_progress", [])
        assert len(wip) == 4, (
            f"Two tasks must produce 4 work_in_progress entries (2 per task), "
            f"got {len(wip)}"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_final_current_task_index_equals_task_count(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from orchestration.graph import graph
        final = graph.invoke(_two_task_state())
        assert final.get("current_task_index") == 2, (
            "After two tasks, current_task_index must be 2"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_user_requirement_unchanged_in_final_state(self, mock_client):
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from orchestration.graph import graph
        req = "Build a Flask REST API."
        final = graph.invoke(_base_state(user_requirement=req,
                                        tasks=SAMPLE_TASKS[:1]))
        assert final.get("user_requirement") == req, (
            "coder_node must never overwrite user_requirement"
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_artifacts_operator_add_accumulates_across_iterations(self, mock_client):
        """
        Verify the operator.add reducer is working correctly.
        If coder_node returned a bare dict instead of a list, LangGraph
        would raise a TypeError while merging artifacts, and this test would fail.
        """
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from orchestration.graph import graph
        final = graph.invoke(_two_task_state())
        artifacts = final.get("artifacts", [])
        assert all(isinstance(a, dict) for a in artifacts), (
            "Every entry in artifacts must be a dict (CodeArtifact). "
            "If you returned a bare dict instead of a list from coder_node, "
            "operator.add cannot merge it into the list."
        )

    @patch("agents.coder_agent.get_llm_client")
    def test_tasks_list_unchanged_in_final_state(self, mock_client):
        """coder_node must never write to state['tasks']."""
        mock_client.return_value.chat.completions.create.return_value = (
            _chat_response(DONE_JSON)
        )
        from orchestration.graph import graph
        final = graph.invoke(_two_task_state())
        assert len(final.get("tasks", [])) == 2, (
            "The tasks list must not be modified by the Coder node"
        )
