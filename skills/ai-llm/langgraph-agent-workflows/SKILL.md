---
name: langgraph-agent-workflows
description: "Use for stateful AI agent workflows with LangGraph in Python. Define StateGraph reducers, bound cyclical retries, persist thread checkpoints with AsyncPostgresSaver and resume human-in-the-loop approvals with interrupt and Command."
---

# LangGraph Stateful & Cyclical Agent Workflows

## When to Use
- Designing multi-step, cyclical AI workflows (plan -> execute -> verify -> self-heal) that exceed single linear chains.
- Persisting resumable thread state, audit history, and time-travel checkpoints via `AsyncPostgresSaver`.
- Pausing high-risk actions (production deployments, database mutations, refunds) behind deterministic human-in-the-loop `interrupt()` gates.
- Fanning out parallel map-reduce worker subgraphs with LangGraph's `Send` primitive.

## Architecture & Core Patterns
1. **Immutable Delta Nodes & Explicit Reducers**: Nodes receive the current `TypedDict` state and MUST return *only* a dictionary of updated fields—never mutate `state` lists/dicts in-place. Declare append/merge semantics explicitly via `Annotated[list[T], operator.add]` or `add_messages`.
2. **Hard Loop Circuit Breakers**: Every cyclical graph edge (`reviewer -> coder`) MUST check an explicit `attempts < max_attempts` counter in state so unrecoverable test failures escalate cleanly instead of looping infinitely.
3. **Side-Effect Placement Around `interrupt()`**: When `interrupt(payload)` pauses execution inside a node, resuming with `Command(resume=...)` *re-executes that node from its top*. Place non-idempotent external mutations strictly *after* `interrupt()` in a separate downstream node (or wrap them in an idempotency check).
4. **Durable Postgres Checkpointing**: Replace `MemorySaver` with `AsyncPostgresSaver` in production so paused human approvals survive pod restarts and horizontal load balancing.

## Implementation Blueprints

### 1. Bounded Cyclical Graph with `interrupt()`, `Command` Routing & `AsyncPostgresSaver`
```python
from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send, interrupt


class MigrationState(TypedDict):
    sql_patch: str
    lint_errors: list[str]
    attempts: int
    max_attempts: int
    approved_by: str | None
    audit_log: Annotated[list[str], operator.add]
    status: Literal["draft", "awaiting_approval", "applied", "failed", "rejected"]


async def draft_sql_node(state: MigrationState) -> dict[str, object]:
    attempt = state["attempts"] + 1
    patch = "ALTER TABLE invoices ADD COLUMN IF NOT EXISTS currency TEXT DEFAULT 'USD';"
    return {
        "sql_patch": patch,
        "attempts": attempt,
        "audit_log": [f"attempt={attempt}: generated SQL patch"],
    }


async def lint_sql_node(
    state: MigrationState,
) -> Command[Literal["draft_sql", "human_approval", "__end__"]]:
    errors: list[str] = []
    if "DROP TABLE" in state["sql_patch"].upper():
        errors.append("Destructive DROP TABLE forbidden without manual override")

    if not errors:
        return Command(
            update={"lint_errors": [], "status": "awaiting_approval"},
            goto="human_approval",
        )
    if state["attempts"] >= state["max_attempts"]:
        return Command(
            update={"lint_errors": errors, "status": "failed", "audit_log": ["circuit_breaker_tripped"]},
            goto=END,
        )
    return Command(update={"lint_errors": errors}, goto="draft_sql")


async def human_approval_node(
    state: MigrationState,
) -> Command[Literal["apply_migration", "__end__"]]:
    # Execution suspends here and persists checkpoint; side-effect lives in `apply_migration`!
    decision = interrupt({
        "question": "Approve production SQL migration?",
        "sql_patch": state["sql_patch"],
    })
    if isinstance(decision, dict) and decision.get("approved") is True:
        reviewer = str(decision.get("reviewer", "unknown"))
        return Command(
            update={"approved_by": reviewer, "audit_log": [f"approved_by={reviewer}"]},
            goto="apply_migration",
        )
    return Command(
        update={"status": "rejected", "audit_log": ["human_rejected"]},
        goto=END,
    )


async def apply_migration_node(state: MigrationState) -> dict[str, object]:
    # Idempotent execution safely isolated after the interrupt boundary
    return {"status": "applied", "audit_log": ["migration_committed"]}


def build_migration_graph(checkpointer: AsyncPostgresSaver):
    builder = StateGraph(MigrationState)
    builder.add_node("draft_sql", draft_sql_node)
    builder.add_node("lint_sql", lint_sql_node)
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("apply_migration", apply_migration_node)

    builder.add_edge(START, "draft_sql")
    builder.add_edge("draft_sql", "lint_sql")
    builder.add_edge("apply_migration", END)
    return builder.compile(checkpointer=checkpointer)
```

### 2. Running & Resuming Persistent Threads + Parallel `Send` Fan-Out
```python
async def run_and_resume_workflow(conn_string: str, thread_id: str) -> MigrationState:
    async with AsyncPostgresSaver.from_conn_string(conn_string) as saver:
        await saver.setup()
        graph = build_migration_graph(saver)
        cfg = {"configurable": {"thread_id": thread_id}, "recursion_limit": 20}

        # Step 1: Run until `interrupt()` pauses before `apply_migration`
        await graph.ainvoke(
            {
                "sql_patch": "",
                "lint_errors": [],
                "attempts": 0,
                "max_attempts": 3,
                "approved_by": None,
                "audit_log": [],
                "status": "draft",
            },
            config=cfg,
        )

        # Step 2: Resume thread after external human sign-off webhook
        final_state = await graph.ainvoke(
            Command(resume={"approved": True, "reviewer": "sre-oncall"}),
            config=cfg,
        )
        return final_state


def fan_out_shards(state: dict[str, list[str]]) -> list[Send]:
    """Dynamic parallel map-reduce fan-out over variable shard lists."""
    return [Send("analyze_shard", {"shard_id": sid}) for sid in state["shards"]]
```

## Anti-Patterns to Avoid
- **Performing non-idempotent API/DB writes BEFORE `interrupt()` inside the same node**: Resuming the node replays every line above `interrupt()`, firing duplicate emails, charges, or SQL writes.
- **Mutating `state["audit_log"].append(...)` directly**: Breaks LangGraph checkpoint diffing and causes duplicate or lost entries across retries. Return `{"audit_log": ["new_item"]}` with an `operator.add` reducer.
- **Cyclical edges without `max_attempts` + `recursion_limit`**: Hits `GraphRecursionError` after burning 25+ expensive LLM turns.
- **Storing unserializable sockets/DB clients inside `StateGraph` state**: Breaks `AsyncPostgresSaver` JSON/msgpack checkpoint serialization; pass runtime clients via `RunnableConfig["configurable"]` or closure injection.

## Verification Commands
```bash
uv run ruff check .
uv run pyright
uv run pytest -q
```
