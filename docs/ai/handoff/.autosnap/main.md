Snapshot 2026-12-13 21:33 on main @ 688ca96 (compaction: auto)

Uncommitted changes (git diff --stat HEAD):
AGENTS.md                                | 16 ++++---
 README.md                                | 27 +++++++++++
 evals/eval-cases.json                    | 29 +++++++++++-
 scripts/hooks/protect-linter-configs.ps1 | 21 +++++++--
 scripts/hooks/protect-linter-configs.sh  |  9 +++-
 scripts/run-skill-evals.py               | 79 ++++++++++++++++++++++++++++----
 skills/09-verify-done/SKILL.md           |  7 ++-
 skills/12-eval-skills/SKILL.md           |  6 ++-
 8 files changed, 168 insertions(+), 26 deletions(-)

Untracked files:
docs/ai/handoff/.autosnap/main.md
docs/proposals/2026-12-13-fix-linter-configs.md
docs/proposals/2026-12-13-fix-linter-configs.patch
scripts/check-golangci-config.ps1
scripts/check-golangci-config.sh

Last commits:
688ca96 chore: enforce LF line endings for shell and Python scripts
6249de1 chore: initial commit of Agentic Foundry plugin
