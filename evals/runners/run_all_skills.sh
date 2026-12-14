#!/usr/bin/env bash
set -euo pipefail

ITERATION="${1:-iteration-1}"
RUNTIMES="${2:-claude,opencode,codex,antigravity}"
MODES="${3:-with_skill,without_skill}"
SKILLS_FILTER="${4:-}"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EVAL_DIR="$REPO_ROOT/evals"
SKILLS_ROOT="$EVAL_DIR/skills"
BATCH_WS="$EVAL_DIR/workspace/$ITERATION"

if [ ! -d "$SKILLS_ROOT" ]; then
  echo "Không tìm thấy thư mục: $SKILLS_ROOT" >&2
  exit 1
fi

mkdir -p "$BATCH_WS"

run_case_in_work_dir() {
  local rt="$1"
  local mode="$2"
  local skill_name="$3"
  local case_id="$4"
  local prompt="$5"
  local skill_fixtures_dir="$6"
  local run_dir="$7"
  local work_dir="$run_dir/work"

  rm -rf "$work_dir"
  mkdir -p "$work_dir"

  if [ -d "$skill_fixtures_dir" ]; then
    cp -R "$skill_fixtures_dir/." "$work_dir/"
  fi

  if [ "$mode" = "without_skill" ]; then
    rm -rf "$work_dir/.claude/skills/$skill_name" "$work_dir/.agents/skills/$skill_name" 2>/dev/null || true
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

export -f run_case_in_work_dir

python3 - <<'PY' "$REPO_ROOT" "$SKILLS_ROOT" "$BATCH_WS" "$RUNTIMES" "$MODES" "$SKILLS_FILTER"
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

repo_root = Path(sys.argv[1])
skills_root = Path(sys.argv[2])
batch_ws = Path(sys.argv[3])
runtimes = [x.strip() for x in sys.argv[4].split(",") if x.strip()]
modes = [x.strip() for x in sys.argv[5].split(",") if x.strip()]
allowed_skills = {x.strip() for x in sys.argv[6].split(",") if x.strip()}

skill_dirs = [
    d for d in sorted(skills_root.iterdir())
    if d.is_dir() and (d / "evals.json").exists() and (not allowed_skills or d.name in allowed_skills)
]

if not skill_dirs:
    print(f"Không có skill hợp lệ nào trong {skills_root}", file=sys.stderr)
    sys.exit(1)

all_rows: list[dict] = []

for sdir in skill_dirs:
    skill_name = sdir.name
    evals_file = sdir / "evals.json"
    gt_file = sdir / "ground-truth.json"
    fixtures_dir = sdir / "fixtures"
    skill_ws = batch_ws / skill_name
    skill_ws.mkdir(parents=True, exist_ok=True)

    evals_data = json.loads(evals_file.read_text(encoding="utf-8"))
    cases = evals_data.get("cases", [])

    print(f"\n=== [{skill_name}] Chạy {len(cases)} case trên {runtimes} ({modes}) ===")

    for rt in runtimes:
        for mode in modes:
            for c in cases:
                case_id = str(c["id"])
                run_dir = skill_ws / rt / mode / case_id
                run_dir.mkdir(parents=True, exist_ok=True)

                env = os.environ.copy()
                env["EVAL_PROMPT"] = str(c.get("prompt", ""))
                cmd = [
                    "bash",
                    "-lc",
                    f'run_case_in_work_dir "{rt}" "{mode}" "{skill_name}" "{case_id}" "$EVAL_PROMPT" "{fixtures_dir}" "{run_dir}"',
                ]
                subprocess.run(cmd, env=env, check=False)

    env_common = os.environ.copy()
    env_common["PYTHONPATH"] = str(repo_root)
    env_common["EVAL_WORKSPACE"] = str(skill_ws)
    env_common["EVAL_EVALS_FILE"] = str(evals_file)
    if gt_file.exists():
        env_common["EVAL_GROUND_TRUTH_FILE"] = str(gt_file)

    norm_code = """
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
"""
    subprocess.run(["python3", "-c", norm_code, str(skill_ws), skill_name], env=env_common, check=False)
    subprocess.run(["pytest", str(repo_root / "evals" / "harness" / "test_skill_evals.py")], env=env_common, check=False)
    subprocess.run(
        [
            "python3",
            str(repo_root / "evals" / "harness" / "summarize_results.py"),
            "--workspace",
            str(skill_ws),
            "--evals",
            str(evals_file),
            "--out-dir",
            str(skill_ws),
        ],
        env=env_common,
        check=False,
    )

    skill_summary_path = skill_ws / "summary.json"
    if skill_summary_path.exists():
        s_rows = json.loads(skill_summary_path.read_text(encoding="utf-8")).get("rows", [])
        for r in s_rows:
            all_rows.append({"skill": skill_name, **r})

all_json_path = batch_ws / "all-skills-summary.json"
all_csv_path = batch_ws / "all-skills-comparison.csv"
all_json_path.write_text(json.dumps({"rows": all_rows}, ensure_ascii=False, indent=2), encoding="utf-8")

if all_rows:
    with all_csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)

print(f"\nHoàn tất eval toàn bộ skill. Báo cáo gộp lưu tại:\n- {all_json_path}\n- {all_csv_path}")
PY
