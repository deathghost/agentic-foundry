from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

RUNTIMES = ["claude", "opencode", "codex", "antigravity"]
MODES = ["with_skill", "without_skill"]


@dataclass
class CellStats:
    runtime: str
    mode: str
    total_runs: int = 0
    passed_runs: int = 0
    rubric_scores_01: list[float] = field(default_factory=list)
    rubric_scores_15: list[float] = field(default_factory=list)
    tokens_list: list[int] = field(default_factory=list)
    trigger_checks: int = 0
    trigger_matched: int = 0

    @property
    def pass_rate(self) -> float:
        return (self.passed_runs / self.total_runs * 100.0) if self.total_runs else 0.0

    @property
    def avg_rubric_01(self) -> float | None:
        return (sum(self.rubric_scores_01) / len(self.rubric_scores_01)) if self.rubric_scores_01 else None

    @property
    def avg_rubric_15(self) -> float | None:
        return (sum(self.rubric_scores_15) / len(self.rubric_scores_15)) if self.rubric_scores_15 else None

    @property
    def avg_tokens(self) -> float:
        return (sum(self.tokens_list) / len(self.tokens_list)) if self.tokens_list else 0.0

    @property
    def total_tokens(self) -> int:
        return sum(self.tokens_list)

    @property
    def trigger_accuracy(self) -> float | None:
        return (self.trigger_matched / self.trigger_checks * 100.0) if self.trigger_checks else None


def _extract_tokens(trace: dict[str, Any], result_obj: dict[str, Any]) -> int:
    tokens_obj = trace.get("tokens")
    if isinstance(tokens_obj, dict):
        if isinstance(tokens_obj.get("total_tokens"), (int, float)) and tokens_obj["total_tokens"] > 0:
            return int(tokens_obj["total_tokens"])
        parts = [
            tokens_obj.get("input_tokens", 0) or 0,
            tokens_obj.get("output_tokens", 0) or 0,
            tokens_obj.get("cached_tokens", 0) or 0,
        ]
        if any(parts):
            return int(sum(parts))
    if isinstance(result_obj.get("total_tokens"), (int, float)):
        return int(result_obj["total_tokens"])
    return 0


def _extract_rubric_scores(result_obj: dict[str, Any], trace: dict[str, Any]) -> tuple[float | None, float | None]:
    score_01: float | None = None
    score_15: float | None = None
    metrics = result_obj.get("metrics") or result_obj.get("metrics_data") or []
    if isinstance(metrics, list):
        for m in metrics:
            if not isinstance(m, dict):
                continue
            name = str(m.get("name", "")).lower()
            if "rubric" in name or "skill quality" in name or "g-eval" in name:
                if isinstance(m.get("score"), (int, float)):
                    score_01 = float(m["score"])
                if isinstance(m.get("raw_score_1_5"), (int, float)):
                    score_15 = float(m["raw_score_1_5"])
                elif isinstance(m.get("score_1_5"), (int, float)):
                    score_15 = float(m["score_1_5"])
                break

    if score_15 is None and isinstance(trace.get("rubric_score_1_5"), (int, float)):
        score_15 = float(trace["rubric_score_1_5"])
    if score_01 is None and score_15 is not None:
        score_01 = max(0.0, min(1.0, (score_15 - 1.0) / 4.0))
    if score_15 is None and score_01 is not None:
        score_15 = round(1.0 + max(0.0, min(1.0, score_01)) * 4.0, 2)
    return score_01, score_15


def _load_eval_expectations(evals_path: Path) -> dict[str, dict[str, Any]]:
    if not evals_path.exists():
        return {}
    data = json.loads(evals_path.read_text(encoding="utf-8"))
    return {c["id"]: c for c in data.get("cases", []) if isinstance(c, dict) and "id" in c}


def collect_stats(workspace_dir: Path, evals_path: Path) -> dict[tuple[str, str], CellStats]:
    stats: dict[tuple[str, str], CellStats] = {
        (rt, md): CellStats(runtime=rt, mode=md) for rt in RUNTIMES for md in MODES
    }
    cases_by_id = _load_eval_expectations(evals_path)

    result_files = sorted(workspace_dir.rglob("eval_result.json")) or sorted(workspace_dir.rglob("trace.json"))
    for file_path in result_files:
        parts = file_path.relative_to(workspace_dir).parts
        runtime = next((p for p in parts if p in RUNTIMES), None)
        mode = next((p for p in parts if p in MODES), None)
        if not runtime or not mode:
            continue

        payload = json.loads(file_path.read_text(encoding="utf-8", errors="replace"))
        if file_path.name == "eval_result.json":
            result_obj = payload
            trace_path = file_path.parent / "trace.json"
            trace_obj = (
                json.loads(trace_path.read_text(encoding="utf-8", errors="replace"))
                if trace_path.exists()
                else payload.get("trace", {})
            )
        else:
            trace_obj = payload
            result_obj = payload.get("eval_result", {})

        case_id = str(trace_obj.get("case_id") or result_obj.get("case_id") or "")
        cell = stats[(runtime, mode)]
        cell.total_runs += 1
        if bool(result_obj.get("passed", False)):
            cell.passed_runs += 1

        s01, s15 = _extract_rubric_scores(result_obj, trace_obj)
        if s01 is not None:
            cell.rubric_scores_01.append(s01)
        if s15 is not None:
            cell.rubric_scores_15.append(s15)

        tok = _extract_tokens(trace_obj, result_obj)
        if tok > 0:
            cell.tokens_list.append(tok)

        case_spec = cases_by_id.get(case_id)
        if mode == "with_skill" and case_spec and isinstance(case_spec.get("should_trigger"), bool):
            if "skill_triggered" in trace_obj:
                cell.trigger_checks += 1
                if bool(trace_obj["skill_triggered"]) is case_spec["should_trigger"]:
                    cell.trigger_matched += 1

    return stats


def _fmt_rubric(cell: CellStats) -> str:
    if cell.avg_rubric_15 is not None and cell.avg_rubric_01 is not None:
        return f"{cell.avg_rubric_15:.2f}/5 ({cell.avg_rubric_01:.2f})"
    if cell.avg_rubric_01 is not None:
        return f"{cell.avg_rubric_01:.2f}"
    return "N/A"


def _fmt_delta_pct(with_val: float, without_val: float) -> str:
    diff = with_val - without_val
    return f"{'+' if diff >= 0 else ''}{diff:.1f} pp"


def _fmt_delta_tokens(with_tok: float, without_tok: float) -> str:
    if without_tok <= 0:
        return "N/A"
    pct = (with_tok - without_tok) / without_tok * 100.0
    return f"{'+' if pct >= 0 else ''}{pct:.1f}%"


def render_markdown_table(stats: dict[tuple[str, str], CellStats]) -> str:
    lines = [
        "| Runtime | Mode | Runs | Pass Rate | Rubric Avg | Avg Tokens | Total Tokens |",
        "| :--- | :--- | ---: | ---: | :--- | ---: | ---: |",
    ]
    for rt in RUNTIMES:
        for md in MODES:
            c = stats[(rt, md)]
            lines.append(
                f"| `{rt}` | `{md}` | {c.total_runs} | {c.pass_rate:.1f}% | "
                f"{_fmt_rubric(c)} | {c.avg_tokens:,.0f} | {c.total_tokens:,} |"
            )

    lines.extend([
        "",
        "### Delta (`with_skill` vs `without_skill`)",
        "",
        "| Runtime | Pass Rate Delta | Rubric (0-1) Delta | Avg Tokens Delta | Trigger Acc (`with_skill`) |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ])
    for rt in RUNTIMES:
        w = stats[(rt, "with_skill")]
        wo = stats[(rt, "without_skill")]
        r_delta = (
            f"{(w.avg_rubric_01 - wo.avg_rubric_01):+.2f}"
            if (w.avg_rubric_01 is not None and wo.avg_rubric_01 is not None)
            else "N/A"
        )
        trig = f"{w.trigger_accuracy:.1f}%" if w.trigger_accuracy is not None else "N/A"
        lines.append(
            f"| `{rt}` | {_fmt_delta_pct(w.pass_rate, wo.pass_rate)} | "
            f"{r_delta} | {_fmt_delta_tokens(w.avg_tokens, wo.avg_tokens)} | {trig} |"
        )
    return "\n".join(lines)


def write_csv_and_json(stats: dict[tuple[str, str], CellStats], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "comparison_summary.csv"
    json_path = out_dir / "summary.json"

    rows: list[dict[str, Any]] = []
    for rt in RUNTIMES:
        w = stats[(rt, "with_skill")]
        wo = stats[(rt, "without_skill")]
        for md, c in [("with_skill", w), ("without_skill", wo)]:
            rows.append({
                "runtime": rt,
                "mode": md,
                "total_runs": c.total_runs,
                "passed_runs": c.passed_runs,
                "pass_rate_pct": round(c.pass_rate, 2),
                "avg_rubric_0_1": round(c.avg_rubric_01, 4) if c.avg_rubric_01 is not None else None,
                "avg_rubric_1_5": round(c.avg_rubric_15, 2) if c.avg_rubric_15 is not None else None,
                "avg_tokens": round(c.avg_tokens, 1),
                "total_tokens": c.total_tokens,
                "trigger_accuracy_pct": round(c.trigger_accuracy, 2) if c.trigger_accuracy is not None else None,
                "pass_rate_delta_pp": round(w.pass_rate - wo.pass_rate, 2),
                "avg_tokens_delta_pct": (
                    round((w.avg_tokens - wo.avg_tokens) / wo.avg_tokens * 100.0, 2)
                    if wo.avg_tokens > 0
                    else None
                ),
            })

    fieldnames = list(rows[0].keys()) if rows else []
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    json_path.write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Tổng hợp kết quả DeepEval theo runtime và mode.")
    parser.add_argument("--workspace", type=Path, default=Path("evals/workspace/iteration-1"))
    parser.add_argument("--evals", type=Path, default=Path("evals/evals.json"))
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()

    out_dir = args.out_dir or args.workspace
    stats = collect_stats(workspace_dir=args.workspace, evals_path=args.evals)
    print(render_markdown_table(stats))
    write_csv_and_json(stats=stats, out_dir=out_dir)


if __name__ == "__main__":
    main()
