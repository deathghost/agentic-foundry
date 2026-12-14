Snapshot 2026-12-14 23:36 on feat/skills-upgrade-a-b @ 688ca96 (compaction: manual)

Uncommitted changes (git diff --stat HEAD):
.claude/commands/subagent-exec.md                  |   7 -
 .claude/settings.json                              |  34 -----
 .gitignore                                         |   3 +
 .opencode/plugins/foundry-gates.ts                 |  21 ++-
 AGENTS.md                                          |  81 +++++++++---
 README.md                                          |  47 ++++++-
 agents/frontend-reviewer.md                        |   9 +-
 agents/go-reviewer.md                              |   9 +-
 agents/java-reviewer.md                            |   9 +-
 agents/spec-auditor.md                             |  31 +++--
 agents/sql-db-reviewer.md                          |   9 +-
 commands/subagent-exec.md                          |   7 +
 evals/eval-cases.json                              | 127 ------------------
 evals/fixtures/lint-any/web/src/api.ts             |   3 -
 .../order-retry-done/internal/domain/retry.go      |  14 --
 .../order-retry-done/internal/domain/retry_test.go |  29 -----
 .../migrations/0002_add_order_retry_count.sql      |   2 -
 .../order-retry-review/internal/domain/retry.go    |  14 --
 .../internal/domain/retry_test.go                  |  14 --
 .../migrations/0002_add_order_retry_count.sql      |   2 -
 .../plans/2026-12-13-order-retry.md                |  15 ---
 .../specs/2026-12-13-order-retry.md                |  28 ----
 .../tech-designs/2026-12-13-order-retry.md         |  18 ---
 evals/fixtures/order-retry/go.mod                  |   3 -
 .../fixtures/order-retry/internal/domain/order.go  |   7 -
…

Untracked files:
.agents/hooks.json
.opencode/commands/plan-loop.md
commands/plan-loop.md
docs/ai/handoff/.autosnap/feat-skills-upgrade-a-b.md
docs/ai/handoff/.autosnap/main.md
docs/eval-skills.md
docs/proposals/2026-12-13-fix-linter-configs.md
docs/proposals/2026-12-13-fix-linter-configs.patch
docs/proposals/2026-12-13-model-tiers-06b-review.md
evals/evals.json
…

Last commits:
688ca96 chore: enforce LF line endings for shell and Python scripts
6249de1 chore: initial commit of Agentic Foundry plugin
