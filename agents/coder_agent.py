"""
Lab 2.2 — Coder Agent
======================

The Coder agent executes coding tasks one at a time using a ReACT loop,
writes the resulting code to disk with the file I/O tools from Module 1,
and reports progress through the shared state.

The new concept in this lab is the **self-looping LangGraph node**.
Instead of running once and exiting, the Coder node sets
state["routing"] = "coder" when more tasks remain, which causes the
graph router in orchestration/graph.py to send control back to the same
node for the next task. When all tasks are done, it sets routing="done"
and the graph exits to END.

This lab has two tasks. Read each docstring in full before writing code.

────────────────────────────────────────────────────────────────────────
OVERVIEW OF THE TWO FUNCTIONS
────────────────────────────────────────────────────────────────────────

  _run_react_loop(task)  →  CodeArtifact
      The ReACT loop. Receives one CodingTask, executes it using the
      LLM and the three file tools, returns a CodeArtifact.

  coder_node(state)  →  dict
      The LangGraph node. Reads the current task by index, calls
      _run_react_loop, appends the artifact and progress notes to state,
      advances the task index, and sets routing for the graph router.

────────────────────────────────────────────────────────────────────────
TASK 1 — _run_react_loop
────────────────────────────────────────────────────────────────────────

Execute one CodingTask using the OpenAI function-calling API and the
three file tools (write_file, read_file, exec_python).

The loop must implement this cycle:
    Assemble messages → call LLM → handle response → repeat

Detailed steps
--------------

1.  Build the initial messages list:

        system  — see System prompt guidance below
        user    — "Complete the following task:\\n\\n" + task description
                  + "\\n\\nAcceptance criteria:\\n" + each criterion on its own line

    Store this list in a local variable (e.g. `messages`). You will
    append to it each iteration.

2.  Enter a loop up to MAX_REACT_ITERATIONS (= 8) times.

    a.  Call the LLM:
            response = client.chat.completions.create(
                model=MODEL_CODER,
                messages=messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
            )
        assistant_msg = response.choices[0].message

    b.  Append the assistant message to messages:
            messages.append(assistant_msg)
        (The OpenAI SDK message object is accepted directly by the API
        on the next call — do not convert it to a dict.)

    c.  If assistant_msg.tool_calls is non-empty:
        For each tool call tc in assistant_msg.tool_calls:
          - Parse arguments:  args = json.loads(tc.function.arguments)
          - Dispatch:         result = dispatch_tool(tc.function.name, args)
          - Append tool result message:
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result),
                })
        Continue to the next loop iteration.

    d.  If assistant_msg.tool_calls is empty (plain text response):
        Try to parse the text as JSON:
            text = assistant_msg.content.strip()
            text = text.lstrip("```json").lstrip("```").rstrip("```").strip()
            parsed = json.loads(text)

        If parsed contains "done": true, the task is complete.
        Build and return a CodeArtifact:
            {
                "task_id":        task["task_id"],
                "file_path":      parsed.get("file_path", task["file_path"]),
                "code":           parsed.get("code", ""),
                "explanation":    parsed.get("explanation", ""),
                "tests_suggested": parsed.get("tests_suggested", []),
                "status":         "complete",
            }

        If parsed does not contain "done": true, or if json.loads()
        raises, treat the message as reasoning text and continue the
        loop (the LLM is still thinking).

3.  If the loop exhausts MAX_REACT_ITERATIONS without a "done" signal:
    Return a failed CodeArtifact:
        {
            "task_id":        task["task_id"],
            "file_path":      task["file_path"],
            "code":           "",
            "explanation":    "ReACT loop reached the iteration limit without completing.",
            "tests_suggested": [],
            "status":         "failed",
        }

4.  Wrap the entire function body in try/except Exception. On any
    uncaught exception, return a failed CodeArtifact:
        {
            "task_id":        task["task_id"],
            "file_path":      task["file_path"],
            "code":           "",
            "explanation":    f"Unexpected error: {exc}",
            "tests_suggested": [],
            "status":         "failed",
        }

System prompt guidance
----------------------
The system prompt must tell the LLM:

  - Its role: "You are an expert Python developer implementing coding
    tasks as part of an autonomous software development team."
  - Available tools: write_file, read_file, exec_python — and what each
    does.
  - The workflow it must follow:
      1. Think through the implementation.
      2. Write the file using write_file.
      3. Verify it runs correctly using exec_python.
      4. When satisfied, respond ONLY with this JSON object (no fences):
             {"done": true, "file_path": "...", "explanation": "...",
              "tests_suggested": ["...", "..."]}
  - Constraints:
      - Write complete, runnable Python files — no placeholders.
      - Follow the acceptance criteria exactly.
      - The "done" JSON must be the entire response — nothing else.

Signature
---------
def _run_react_loop(task: CodingTask) -> CodeArtifact

────────────────────────────────────────────────────────────────────────
TASK 2 — coder_node
────────────────────────────────────────────────────────────────────────

The LangGraph node function. Orchestrates task execution and controls
the self-loop through the routing field.

Steps
-----
1.  Read the current task:
        idx  = state["current_task_index"]
        task = state["tasks"][idx]

2.  Log start:  f"Coder Agent: starting {task['task_id']} — {task['title']}."

3.  Call _run_react_loop(task).

4.  Log completion:
        f"Coder Agent: {task['task_id']} {artifact['status']}. "
        f"File: {artifact['file_path']}."

5.  Advance the index:   next_index = idx + 1

6.  Determine routing:
        if next_index < len(state["tasks"]):
            routing = "coder"   # more tasks remain — loop back
        else:
            routing = "done"    # all tasks complete — exit to END

7.  Return the partial state update.

Return dict (normal path)
--------------------------
{
    "artifacts":           [artifact],      # single-item list for operator.add
    "work_in_progress":    [log1, log2],    # two-item list for operator.add
    "current_task_index":  next_index,
    "routing":             "coder" | "done",
    "error":               "",
}

Return dict (index out of range or unexpected exception)
---------------------------------------------------------
{
    "artifacts":           [],
    "work_in_progress":    [f"Coder Agent: fatal error — {exc}"],
    "current_task_index":  state.get("current_task_index", 0),
    "routing":             "done",
    "error":               str(exc),
}

Important details
-----------------
- "artifacts" must always be a list (even a one-item list) because the
  operator.add reducer concatenates lists. Returning a bare dict makes
  LangGraph raise a TypeError when it merges the update.
- "work_in_progress" must also always be a list[str].
- The node must never raise. Wrap the entire body in try/except and
  return the error dict on failure.
- A failed artifact (status="failed") is still appended to artifacts —
  it is a legitimate record that the task was attempted.

Signature
---------
def coder_node(state: CoderState) -> dict
"""

import json
from state import CoderState, CodingTask, CodeArtifact
from tools.file_tools import TOOL_SCHEMAS, dispatch_tool
from llm_client import get_llm_client, MODEL_CODER

MAX_REACT_ITERATIONS = 8


# ── Task 1 ───────────────────────────────────────────────────────────────────

def _run_react_loop(task: CodingTask) -> CodeArtifact:
    """
    Execute one CodingTask using the ReACT loop and file tools.

    Parameters
    ----------
    task : CodingTask
        The task to implement. Read task["description"],
        task["acceptance_criteria"], task["task_id"], task["file_path"].

    Returns
    -------
    CodeArtifact
        status="complete" on success, status="failed" on loop exhaustion
        or any unhandled exception.
    """
    raise NotImplementedError(
        "TODO: implement _run_react_loop — see Task 1 in the docstring above."
    )


# ── Task 2 ───────────────────────────────────────────────────────────────────

def coder_node(state: CoderState) -> dict:
    """
    Coder node — executes the current task and advances the task index.

    This is the LangGraph node function. It self-loops by setting
    routing="coder" when more tasks remain, or routing="done" when all
    tasks are complete.

    Parameters
    ----------
    state : CoderState
        Current graph state. Reads current_task_index and tasks.

    Returns
    -------
    dict
        Partial state update. Keys: artifacts, work_in_progress,
        current_task_index, routing, error.
    """
    raise NotImplementedError(
        "TODO: implement coder_node — see Task 2 in the docstring above."
    )
