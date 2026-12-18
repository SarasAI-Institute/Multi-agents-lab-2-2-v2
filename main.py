"""
Lab 2.2 — Entry Point
======================

Runs the Coder agent against the fixture task list from fixtures.py.
The PM agent is not involved in this lab — the task list is pre-built.

Usage
-----
    python main.py
"""

from dotenv import load_dotenv
load_dotenv()

from orchestration.graph import graph
from state import CoderState
from fixtures import SAMPLE_TASKS, SAMPLE_TECH_SPEC


def run() -> None:
    initial: CoderState = {
        "user_requirement": (
            "Build a small Flask REST API with /health and /items endpoints."
        ),
        "tech_spec": SAMPLE_TECH_SPEC,
        "tasks": SAMPLE_TASKS,
        "work_in_progress": [],
        "routing": "",
        "error": "",
        "artifacts": [],
        "current_task_index": 0,
    }

    print(f"\n{'='*70}")
    print(f"TASKS: {len(SAMPLE_TASKS)}")
    for t in SAMPLE_TASKS:
        print(f"  {t['task_id']}  {t['title']}  →  {t['file_path']}")
    print(f"{'='*70}\n")

    final = graph.invoke(initial)

    # Progress log
    print("[PROGRESS LOG]")
    for note in final.get("work_in_progress", []):
        print(f"  {note}")

    if final.get("error"):
        print(f"\n[ERROR] {final['error']}")

    # Artifact summary
    artifacts = final.get("artifacts", [])
    print(f"\n[ARTIFACTS — {len(artifacts)} produced]")
    for art in artifacts:
        icon = "✓" if art["status"] == "complete" else "✗"
        print(f"  {icon} {art['task_id']}  {art['file_path']}")
        print(f"      {art['explanation'][:120]}")
        if art["tests_suggested"]:
            print(f"      Suggested tests: {len(art['tests_suggested'])}")

    print(f"\n{'='*70}")
    complete = sum(1 for a in artifacts if a["status"] == "complete")
    print(f"Complete: {complete}/{len(SAMPLE_TASKS)} tasks")


if __name__ == "__main__":
    run()
