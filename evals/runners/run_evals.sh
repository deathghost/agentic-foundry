#!/usr/bin/env bash
set -euo pipefail

ITERATION="${1:-iteration-1}"
SKILL_NAME="${2:-code-reviewer}"
RUNTIMES="${3:-claude,opencode,codex,antigravity}"
MODES="${4:-with_skill,without_skill}"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EVAL_DIR="$REPO_ROOT/evals"
WS_ROOT="$EVAL_DIR/workspace/$ITERATION"

mkdir -p "$WS_ROOT"

run_single_case() {
  local rt="$1"
  local mode="$2"
  local case_id="$3"
  local prompt="$4"
  local run_dir="$WS_ROOT/$rt/$mode/$case_id"
  local work_dir="$run_dir/work"

  rm -rf "$work_dir"
  mkdir -p "$work_dir"

  if [ -d "$EVAL_DIR/fixtures" ]; then
    cp -R "$EVAL_DIR/fixtures/." "$work_dir/"
  fi

  if [ "$mode" = "without_skill" ]; then
    rm -rf "$work_dir/.claude/skills/$SKILL_NAME" "$work_dir/.agents/skills/$SKILL_NAME" 2>/dev/null || true
  fi

  case "$rt" in
    claude)
      claude -p "$prompt" --output-format json > "$run_dir/result.json" 2> "$run_dir/stderr.log" || true
      ;;
    opencode)
      opencode run "$prompt" --format json > "$run_dir/events.jsonl" 2> "$run_dir/stderr.log" || true
      ;;
    codex)
      codex exec --cd "$work_dir" "$prompt" > "$run_dir/last_message.txt" 2> "$run_dir/stderr.log" || true
      ;;
    antigravity)
      agy run "$prompt" > "$run_dir/response.md" 2> "$run_dir/stderr.log" || true
      ;;
    *)
      echo "Unknown runtime: $rt" >&2
      exit 1
      ;;
  esac
}

export -f run_single_case
export ITERATION SKILL_NAME REPO_ROOT EVAL_DIR WS_ROOT

python3 - <<'PY' "$EVAL_DIR/evals.json" "$RUNTIMES" "$MODES" "$WS_ROOT" "$SKILL_NAME"
import json, os, subprocess, sys
from pathlib import Path

evals_path, runtimes_raw, modes_raw, ws_root, skill_name = sys.argv[1:6]
cases = json.loads(Path(evals_path).read_text(encoding="utf-8")).get("cases", [])
runtimes = [x.strip() for x in runtimes_raw.split(",") if x.strip()]
modes = [x.strip() for x in modes_raw.split(",") if x.strip()]

for rt in runtimes:
    for mode in modes:
        for c in cases:
            cmd = ["bash", "-lc", f'run_single_case "{rt}" "{mode}" "{c["id"]}" "$EVAL_PROMPT"']
            env = os.environ.copy()
            env["EVAL_PROMPT"] = c["prompt"]
            subprocess.run(cmd, env=env, check=False)
PY

PYTHONPATH="$REPO_ROOT" python3 - <<'PY' "$WS_ROOT" "$SKILL_NAME"
import sys
from pathlib import Path
from evals.harness.adapters import normalize_run

ws_root = Path(sys.argv[1])
skill_name = sys.argv[2]
for rt_dir in sorted(ws_root.iterdir()):
    if not rt_dir.is_dir():
        continue
    for mode_dir in sorted(rt_dir.iterdir()):
        if not mode_dir.is_dir():
            continue
        for case_dir in sorted(mode_dir.iterdir()):
            if not case_dir.is_dir():
                continue
            trace = normalize_run(rt_dir.name, case_dir, case_dir.name, skill_name, mode_dir.name)
            (case_dir / "trace.json").write_text(trace.to_json(), encoding="utf-8")
PY

PYTHONPATH="$REPO_ROOT" EVAL_WORKSPACE="$WS_ROOT" pytest "$EVAL_DIR/harness/test_skill_evals.py" || true
PYTHONPATH="$REPO_ROOT" python3 "$EVAL_DIR/harness/summarize_results.py" --workspace "$WS_ROOT" --evals "$EVAL_DIR/evals.json"
