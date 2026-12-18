"""
Shared state schema for the Coder Agent (Lab 2.2).

CoderState is a superset of PMState from Lab 2.1. All fields from
Lab 2.1 are preserved unchanged so that CoderState can be used
directly in the combined pipeline in Lab 2.3 — the PM node writes
to its fields, the Coder node reads from them and writes to its own.

You do not need to modify this file.

New in Lab 2.2
--------------
CodeArtifact
    The structured output produced by the Coder for each completed task.
    Carries the generated code, an explanation, suggested test cases,
    and a success flag.

CoderState
    Extends PMState with:
      - artifacts      list of CodeArtifact, accumulated with operator.add
      - current_task_index  int pointer into tasks[]

Routing values used in Lab 2.2
-------------------------------
"coder"   — loop back to coder_node (more tasks remain)
"done"    — exit to END (all tasks complete, or unrecoverable error)
"""

import operator
from typing import Annotated
from typing_extensions import TypedDict


# ── Carried forward from Lab 2.1 (unchanged) ─────────────────────────────────

class CodingTask(TypedDict):
    """A single unit of coding work handed off from the PM to the Coder."""
    task_id: str
    title: str
    description: str
    acceptance_criteria: list[str]
    status: str        # "pending" → "complete" | "failed"
    file_path: str


# ── New in Lab 2.2 ────────────────────────────────────────────────────────────

class CodeArtifact(TypedDict):
    """
    The output produced by the Coder agent for one completed task.

    Fields
    ------
    task_id : str
        Matches the CodingTask this artifact satisfies.
    file_path : str
        The file the Coder wrote (mirrors CodingTask.file_path).
    code : str
        The complete file content that was written to disk.
        Empty string if status is "failed".
    explanation : str
        One-paragraph summary of what was implemented and any
        notable design decisions.
    tests_suggested : list[str]
        Natural-language descriptions of test cases the Coder
        recommends. Not code — just descriptions. Empty list if none.
    status : str
        "complete" — the task was finished successfully.
        "failed"   — the ReACT loop hit the iteration limit, a tool
                     returned an unrecoverable error, or an exception
                     was raised.
    """
    task_id: str
    file_path: str
    code: str
    explanation: str
    tests_suggested: list[str]
    status: str


class CoderState(TypedDict):
    """
    State for the Coder agent graph (Lab 2.2).

    Fields inherited from PMState (Lab 2.1)
    ----------------------------------------
    user_requirement : str
        The original user requirement. Never modified.

    tech_spec : str
        The technical specification. In Lab 2.2 this is pre-populated
        by the fixture in main.py so the Coder has context.

    tasks : list[CodingTask]
        The task list. In Lab 2.2 this is pre-populated by the fixture.
        The Coder reads from it but never writes to it.

    work_in_progress : Annotated[list[str], operator.add]
        Shared progress log. The Coder appends two entries per task:
        one when it starts and one when it finishes.

    routing : str
        "coder" → loop back | "done" → END.

    error : str
        Empty on success; set on unrecoverable failure.

    New fields (Lab 2.2)
    ---------------------
    artifacts : Annotated[list[CodeArtifact], operator.add]
        One CodeArtifact per completed task, accumulated across all
        iterations of the self-loop. operator.add appends each new
        artifact rather than overwriting the list.

    current_task_index : int
        Zero-based pointer into tasks[]. The Coder reads
        tasks[current_task_index], executes it, then increments this
        field before returning. The graph router uses routing to decide
        whether to loop or exit — it does not inspect this field.
    """
    user_requirement: str
    tech_spec: str
    tasks: list[CodingTask]
    work_in_progress: Annotated[list[str], operator.add]
    routing: str
    error: str
    # ── new ──
    artifacts: Annotated[list[CodeArtifact], operator.add]
    current_task_index: int
