# Lab 2.2 — Coder Agent

**Module 2 · Lab 2.2**
Build Autonomous Multi-Agent Systems · Saras AI Institute

---

> **Python version:** Use **Python 3.11–3.13** (Python 3.14+ is not yet supported by all dependencies such as `chromadb`/`onnxruntime`).

## What you are building

The Coder agent is the second node in the multi-agent software
development team. It receives coding tasks one at a time, implements
each using the ReACT loop and file tools from Module 1, and reports
results through shared state.

The new concept in this lab is the **self-looping LangGraph node**.
Instead of running once and exiting, the Coder node sets
`state["routing"] = "coder"` when more tasks remain, which causes the
graph router to send control back to the same node for the next task.
When all tasks are done it sets `routing = "done"` and the graph exits.

This matters because each loop iteration is a separate LangGraph step —
state is checkpointed after every task, and the QA agent added in Module 3 slots in between iterations without requiring any changes here.

In this lab you work from a **pre-built task fixture** (in `fixtures.py`)
so you can test the Coder in isolation without a live PM agent. In Lab
2.3 the two agents are wired together.

---

## Repo structure

```
lab2.2/
├── .devcontainer/
│   └── devcontainer.json       # Codespaces config — do not modify
├── agents/
│   └── coder_agent.py          # ← YOUR WORK
├── orchestration/
│   └── graph.py                # Pre-provided graph wiring — do not modify
├── tools/
│   └── file_tools.py           # Carried forward from Module 1 — do not modify
├── tests/
│   └── test_lab22.py           # Test suite — do not modify
├── fixtures.py                 # Pre-built task list — do not modify
├── llm_client.py               # Shared OpenRouter client — do not modify
├── state.py                    # CoderState TypedDict — do not modify
├── main.py                     # Entry point — do not modify
└── requirements.txt
```

**You only edit `agents/coder_agent.py`.**

---

## Setup

Your Codespace is pre-configured. The `OPENROUTER_API_KEY` secret is
injected automatically.

Verify your environment:

```bash
python -c "from llm_client import get_llm_client; print('Client OK')"
python -c "from tools.file_tools import dispatch_tool; print('Tools OK')"
```

---

## Your tasks

Both functions are in `agents/coder_agent.py`. Read each docstring
fully before writing any code.

### Task 1 — `_run_react_loop(task)`

Implement the ReACT loop for a single `CodingTask`. The loop:

1. Builds an initial messages list (system prompt + user task)
2. Calls the LLM with `tools=TOOL_SCHEMAS, tool_choice="auto"`
3. If the response contains tool calls — dispatches each via
   `dispatch_tool()`, appends tool result messages, continues
4. If the response is plain text — tries to parse as JSON; if it
   contains `"done": true`, builds and returns a `CodeArtifact`
5. On loop exhaustion (8 iterations) or any exception — returns a
   failed `CodeArtifact`

The done signal the LLM must produce:
```json
{"done": true, "file_path": "...", "explanation": "...", "tests_suggested": [...]}
```

### Task 2 — `coder_node(state)`

The LangGraph node. For each call it:

1. Reads `state["tasks"][state["current_task_index"]]`
2. Logs start, calls `_run_react_loop`, logs completion
3. Returns `[artifact]` as a **list** (required by the `operator.add` reducer)
4. Increments `current_task_index`
5. Sets `routing="coder"` if more tasks remain, `"done"` if finished
6. Never raises — wraps everything in try/except

---

## Running the tests

```bash
pytest tests/test_lab22.py -v
```

All 41 tests are mocked — no API calls are made. All should pass when
your implementation is correct.

---

## Running the full agent

```bash
python main.py
```

This runs the Coder against the two-task fixture in `fixtures.py` and
prints a progress log and artifact summary.

---

## Success criteria

- `pytest tests/test_lab22.py` passes all 41 tests
- `python main.py` loops twice (once per task), prints two artifact
  entries with `✓` status, and writes `src/app.py` to disk
- Introducing a deliberate failure (e.g. bad task index) causes the
  node to return an error dict — it never raises out of the graph

---

## Key concepts this lab teaches

**The self-loop pattern.** A conditional edge from `coder_node` back to
itself is how LangGraph expresses iteration over a variable-length task
list without a Python for-loop inside the node. Read `orchestration/graph.py`
to see how `route_after_coder` reads `state["routing"]` to decide whether
to loop or exit.

**The `operator.add` reducer on `artifacts`.** Every call to `coder_node`
must return `"artifacts": [artifact]` — a single-item list. LangGraph's
`operator.add` reducer appends this to the accumulated list. If you return
a bare dict, the reducer can't add it to the list: the run stops with
`TypeError: can only concatenate list (not "dict") to list`, and the test
`test_artifacts_operator_add_accumulates_across_iterations` fails.

**Tool result messages.** After dispatching a tool call, you must append
a message with `role="tool"`, `tool_call_id`, and `content=json.dumps(result)`
before the next LLM call. Without this, the API raises an error because
it sees a tool call without a corresponding result.

**Nodes must not raise.** Wrap `coder_node`'s entire body in try/except.
A raised exception crashes the graph and loses all accumulated state.
Errors belong in `state["error"]`, not in the call stack.

---

## Common errors

| Symptom | Likely cause |
|---------|-------------|
| `TypeError: can only concatenate list (not "dict") to list` | Returned `artifact` (bare dict) instead of `[artifact]` (list) — `operator.add` can only add a list to a list |
| Loop never exits even with a done signal | Missing `if parsed.get("done"): return ...` after parsing |
| `BadRequestError` from OpenAI on second iteration | Tool result not appended — the API requires a `role="tool"` message after every tool call |
| Loop makes 9+ calls | No iteration counter — use `for _ in range(MAX_REACT_ITERATIONS)` |
| Second task never runs | `routing` always set to `"done"` — check `next_index < len(state["tasks"])` |
