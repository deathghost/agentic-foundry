Snapshot 2026-12-19 22:37 on feat/eval-hybrid @ d464e83 (compaction: auto)

Uncommitted changes (git diff --stat HEAD):
docs/eval-skills.md                                |  89 -------
 evals/eval-cases.json                              | 276 ++++++++++++++++++++
 evals/evals.json                                   | 208 ---------------
 evals/fixtures/billing.spec.ts                     |  33 ---
 evals/fixtures/clean-circuit-breaker.go            |  52 ----
 evals/fixtures/corrupt-patch.txt                   |   8 -
 evals/fixtures/empty-diff.patch                    |   0
 evals/fixtures/go-async-context.patch              |  26 --
 evals/fixtures/lint-any/web/src/api.ts             |   3 +
 .../order-retry-done/internal/domain/retry.go      |  14 +
 .../order-retry-done/internal/domain/retry_test.go |  29 +++
 .../migrations/0002_add_order_retry_count.sql      |   2 +
 .../order-retry-review/internal/domain/retry.go    |  14 +
 .../internal/domain/retry_test.go                  |  14 +
 .../migrations/0002_add_order_retry_count.sql      |   2 +
 .../plans/2026-12-13-order-retry.md                |  46 ++++
 .../specs/2026-12-13-order-retry.md                |  28 ++
 .../tech-designs/2026-12-13-order-retry.md         |  18 ++
 evals/fixtures/order-retry/go.mod                  |   3 +
 .../fixtures/order-retry/internal/domain/order.go  |   7 +
 evals/fixtures/sample-diff.patch                   |  38 ---
 evals/ground-truth.json                            | 130 ----------
 evals/harness/__init__.py                          |   0
 evals/harness/adapters.py                          | 264 -------------------
 evals/harness/config_loader.py                     |  33 ---
…

Untracked files:
evals/fixtures/order-retry-fix-ledger-gitdir/agentic-sdd/2026-12-13-order-retry/progress.md
evals/fixtures/order-retry-plan-draft/docs/agentic-workflow/plans/2026-12-13-order-retry.md
evals/fixtures/order-retry-spec-draft/docs/agentic-workflow/specs/2026-12-13-order-retry.md
evals/rubric.md
evals/scenarios.json
scripts/check-plugin-static.py
scripts/run-scenario-evals.py

Last commits:
d464e83 feat: upgrade workflow skills, add plan loop and fix-loop limits
688ca96 chore: enforce LF line endings for shell and Python scripts
6249de1 chore: initial commit of Agentic Foundry plugin
