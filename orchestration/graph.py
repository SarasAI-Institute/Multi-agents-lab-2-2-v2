"""
Lab 2.2 — LangGraph Graph Definition
======================================

Wires the Coder node into a self-looping StateGraph.
You do not need to modify this file.

Graph structure
---------------

    [START]
       │
       ▼
  [coder_node] ◄──────────────────────┐
       │                              │
       ▼  route_after_coder           │
    routing == "coder" ───────────────┘  (loop back — more tasks remain)
    routing == "done"  ──────────────► [END]

The self-loop is implemented as a conditional edge from coder_node back
to itself. LangGraph supports this natively: the node name in
add_conditional_edges can be the same node name it came from.

Why a self-loop instead of a for-loop inside the node?
-------------------------------------------------------
Each iteration of the self-loop is a separate LangGraph "step". This
means LangGraph checkpoints state after every task, so:
  - You can inspect intermediate state in LangSmith (added in Module 4).
  - If the process crashes mid-run, it can be resumed from the last
    checkpoint rather than from scratch.
  - Adding the QA agent in Lab 2.3 only requires inserting a new node
    between the Coder's iterations — no changes to this file or to the
    Coder node itself.

A plain for-loop inside coder_node would lose all these properties.

How route_after_coder works
----------------------------
It reads state["routing"], which coder_node sets before returning:
  "coder" → return "coder_node"  (sends control back to the same node)
  anything else → return END     (exits the graph)
"""

from langgraph.graph import StateGraph, START, END

from state import CoderState
from agents.coder_agent import coder_node


def route_after_coder(state: CoderState) -> str:
    """Return the next node name based on state["routing"]."""
    if state.get("routing") == "coder":
        return "coder_node"
    return END


def build_graph() -> StateGraph:
    """Construct and compile the self-looping Coder agent graph."""
    builder = StateGraph(CoderState)

    builder.add_node("coder_node", coder_node)

    builder.add_edge(START, "coder_node")
    builder.add_conditional_edges("coder_node", route_after_coder)

    return builder.compile()


# Compiled graph — import this in main.py and tests.
graph = build_graph()
