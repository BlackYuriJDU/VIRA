# Product roadmap

The canonical product roadmap lives at the repository root:

**[ROADMAP.md](https://github.com/Vishalsng112/VIRA/blob/main/ROADMAP.md)**

It defines the maturity phases, acceptance criteria, deferred research and
success metrics. The task-level work queue is the
[execution roadmap](dev/roadmap/execution.md); agents and contributors should
pick tasks from there. Subsystem roadmaps hold implementation detail:

- [Execution roadmap](dev/roadmap/execution.md) — concrete tasks, acceptance
  tests and dependencies
- [Server roadmap](dev/roadmap/server.md)
- [Client roadmap](dev/roadmap/client.md)
- [Agent roadmap](dev/roadmap/agents.md)

## Current priority: P0 — Green baseline and migration truth

The product phases are complete enough to stop treating positioning as the next
engineering task. The immediate work is to finish the Pydantic-first tooling
migration cleanly:

1. Fix the remaining failing test and make the approval boundary explicit.
2. Make the shipped configuration safe for a local first run.
3. Remove stale pre-migration paths and tool names from first-read docs.
4. Prove every domain MCP server works over real stdio.

See the [execution roadmap](dev/roadmap/execution.md) for the exact task list. The [five-minute proof](user/demo.md) and
[security overview](user/security.md) remain the user-facing evidence.
