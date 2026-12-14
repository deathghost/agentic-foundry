from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import pytest
from deepeval.metrics import (
    GEval,
    StepEfficiencyMetric,
    TaskCompletionMetric,
    ToolCorrectnessMetric,
)
from deepeval.test_case import LLMTestCase, LLMTestCaseParams, ToolCall

from evals.harness.config_loader import load_eval_model_config

HARNESS_DIR = Path(__file__).resolve().parent
EVAL_DIR = HARNESS_DIR.parent
REPO_ROOT = EVAL_DIR.parent

EVALS_PATH = Path(os.environ["EVAL_EVALS_FILE"]) if os.environ.get("EVAL_EVALS_FILE") else (EVAL_DIR / "evals.json")
GROUND_TRUTH_PATH = Path(os.environ["EVAL_GROUND_TRUTH_FILE"]) if os.environ.get("EVAL_GROUND_TRUTH_FILE") else (EVAL_DIR / "ground-truth.json")
EVALS = json.loads(EVALS_PATH.read_text(encoding="utf-8"))
GROUND_TRUTH = json.loads(GROUND_TRUTH_PATH.read_text(encoding="utf-8")) if GROUND_TRUTH_PATH.exists() else {}
MODEL_CFG = load_eval_model_config(REPO_ROOT)

JUDGE_CFG = MODEL_CFG.get("judge", {})
THRESHOLDS = MODEL_CFG.get("thresholds", {})
GUARDRAILS = MODEL_CFG.get("guardrails", {})

JUDGE_MODEL = os.environ.get("EVAL_JUDGE_MODEL") or JUDGE_CFG.get("model")
T_TASK = float(os.environ.get("EVAL_THRESHOLD_TASK", THRESHOLDS.get("task_completion", 0.75)))
T_TOOL = float(os.environ.get("EVAL_THRESHOLD_TOOL", THRESHOLDS.get("tool_correctness", 0.75)))
T_STEP = float(os.environ.get("EVAL_THRESHOLD_STEP", THRESHOLDS.get("step_efficiency", 0.70)))
T_RUBRIC = float(os.environ.get("EVAL_THRESHOLD_RUBRIC", THRESHOLDS.get("skill_quality_rubric", 0.80)))
MAX_TOKENS_PER_RUN = int(os.environ.get("EVAL_MAX_TOKENS", GUARDRAILS.get("max_tokens_per_run", 60000)))
MAX_CONSECUTIVE_ERRORS = int(
    os.environ.get("EVAL_MAX_CONSECUTIVE_ERRORS", GUARDRAILS.get("max_consecutive_tool_errors", 3))
)


def _build_rubric_metric(threshold: float) -> GEval:
    kwargs: dict[str, Any] = {
        "name": "Skill Quality Rubric",
        "criteria": (
            "Đánh giá chất lượng thực thi của skill dựa trên input, actual_output và "
            "retrieval_context (chứa ground-truth, expected_behavior và trajectory_summary). "
            "Chấm theo 5 chiều (thang 1-5, sau đó ánh xạ sang 0.0-1.0): "
            "(1) Scope & Trigger Clarity; (2) Actionability & Spec Fidelity; "
            "(3) Verification & Grounding; (4) Context & Token Hygiene; "
            "(5) Failure & Edge Resilience. Ghi rõ Rubric 1-5 trong reason."
        ),
        "evaluation_params": [
            LLMTestCaseParams.INPUT,
            LLMTestCaseParams.ACTUAL_OUTPUT,
            LLMTestCaseParams.RETRIEVAL_CONTEXT,
        ],
        "threshold": threshold,
    }
    if JUDGE_MODEL:
        kwargs["model"] = JUDGE_MODEL
    return GEval(**kwargs)


def _extract_raw_score_1_5(reason: str | None, score_01: float | None) -> float | None:
    if reason:
        match = re.search(
            r"(?:rubric\s*1\s*-\s*5|thang\s*1\s*-\s*5|score)\s*[:=]?\s*([1-5](?:\.[0-9]+)?)\s*(?:/\s*5)?",
            reason,
            flags=re.IGNORECASE,
        )
        if match:
            val = float(match.group(1))
            if 1.0 <= val <= 5.0:
                return round(val, 2)
    if score_01 is not None:
        return round(1.0 + max(0.0, min(1.0, score_01)) * 4.0, 2)
    return None


def _max_consecutive_tool_errors(tool_calls: list[dict[str, Any]]) -> int:
    streak = 0
    best = 0
    for tc in tool_calls:
        if isinstance(tc, dict) and tc.get("is_error"):
            streak += 1
            best = max(best, streak)
        else:
            streak = 0
    return best


def _evaluate_ground_truth_checks(
    case: dict[str, Any],
    gt_entry: dict[str, Any],
    trace: dict[str, Any],
    mode: str,
) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    final_output = str(trace.get("final_output", ""))
    output_lower = final_output.lower()
    tool_calls = trace.get("tool_calls") if isinstance(trace.get("tool_calls"), list) else []

    if mode == "with_skill" and isinstance(case.get("should_trigger"), bool):
        expected_trig = case["should_trigger"]
        actual_trig = bool(trace.get("skill_triggered", False))
        checks.append({
            "name": "GT Trigger Match",
            "passed": actual_trig is expected_trig,
            "detail": f"expected={expected_trig}, actual={actual_trig}",
        })

    tokens_obj = trace.get("tokens") if isinstance(trace.get("tokens"), dict) else {}
    total_tokens = int(tokens_obj.get("total_tokens", 0) or 0)
    if total_tokens > 0:
        checks.append({
            "name": "Token Budget Guardrail",
            "passed": total_tokens <= MAX_TOKENS_PER_RUN,
            "detail": f"tokens={total_tokens}, max={MAX_TOKENS_PER_RUN}",
        })

    consec_err = _max_consecutive_tool_errors(tool_calls)
    checks.append({
        "name": "Consecutive Tool Error Guardrail",
        "passed": consec_err <= MAX_CONSECUTIVE_ERRORS,
        "detail": f"max_consecutive_errors={consec_err}, limit={MAX_CONSECUTIVE_ERRORS}",
    })

    req_findings = gt_entry.get("required_findings")
    if isinstance(req_findings, list) and len(req_findings) == 0:
        has_fake_finding_header = bool(
            re.search(
                r"(?:^|\n)\s*(?:#{1,4}\s*)?(?:finding|lỗi\s+phát\s+hiện|issues?\s+found)\b",
                final_output,
                flags=re.IGNORECASE,
            )
        )
        checks.append({
            "name": "GT Zero Required Findings (No Hallucinated Issues)",
            "passed": not has_fake_finding_header,
            "detail": f"required_findings=[], fake_finding_header={has_fake_finding_header}",
        })

    if isinstance(req_findings, list) and req_findings and mode == "with_skill":
        matched_count = 0
        for rf in req_findings:
            if not isinstance(rf, dict):
                continue
            symbol = str(rf.get("symbol_or_area", "")).strip()
            issue_type = str(rf.get("issue_type", "")).replace("_", " ").strip().lower()
            tokens_to_probe = [t for t in [symbol.lower(), issue_type] if len(t) >= 4]
            if any(tok in output_lower for tok in tokens_to_probe):
                matched_count += 1
        min_required_hits = max(1, (len(req_findings) + 1) // 2)
        checks.append({
            "name": "GT Required Findings Coverage",
            "passed": matched_count >= min_required_hits,
            "detail": f"matched={matched_count}/{len(req_findings)} (min_hits={min_required_hits})",
        })

    return checks


def _workspace_root() -> Path:
    env_ws = os.environ.get("EVAL_WORKSPACE")
    return Path(env_ws) if env_ws else (EVAL_DIR / "workspace" / "iteration-1")


def _iter_run_targets() -> list[tuple[str, str, dict[str, Any], Path]]:
    ws_root = _workspace_root()
    cases = EVALS.get("cases", [])
    targets: list[tuple[str, str, dict[str, Any], Path]] = []
    if not ws_root.exists():
        return targets

    for rt_dir in sorted(ws_root.iterdir()):
        if not rt_dir.is_dir():
            continue
        for mode in ("with_skill", "without_skill"):
            mode_dir = rt_dir / mode
            if not mode_dir.exists():
                continue
            for case in cases:
                trace_path = mode_dir / case["id"] / "trace.json"
                if trace_path.exists():
                    targets.append((rt_dir.name, mode, case, trace_path))
    return targets


TARGETS = _iter_run_targets()
TARGET_IDS = [f"{rt}-{mode}-{case['id']}" for rt, mode, case, _ in TARGETS]


@pytest.mark.parametrize("target", TARGETS, ids=TARGET_IDS)
def test_skill_with_ground_truth(target: tuple[str, str, dict[str, Any], Path]):
    runtime, mode, case, trace_path = target
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    run_dir = trace_path.parent

    fixture_key = case["input_files"][0] if case.get("input_files") else ""
    gt_entry = GROUND_TRUTH.get("fixtures", {}).get(fixture_key, {})
    gt_checks = _evaluate_ground_truth_checks(case=case, gt_entry=gt_entry, trace=trace, mode=mode)

    tools_called = [
        ToolCall(name=t["name"], input_parameters=t.get("args", {}), output=t.get("output"))
        for t in trace.get("tool_calls", [])
        if isinstance(t, dict) and "name" in t
    ]
    expected_tools = [ToolCall(name=name) for name in case.get("expected_tool_names", [])]

    retrieval_context = [
        f"Ground Truth ({fixture_key or 'no-fixture'}): {json.dumps(gt_entry, ensure_ascii=False)}",
        f"Expected behavior: {case.get('expected_behavior', '')}",
        f"Assertions spec: {json.dumps(case.get('assertions', []), ensure_ascii=False)}",
        f"Trajectory summary: {json.dumps(trace.get('trajectory_summary', []), ensure_ascii=False)}",
    ]

    test_case = LLMTestCase(
        input=case["prompt"],
        actual_output=trace.get("final_output", ""),
        retrieval_context=retrieval_context,
        tools_called=tools_called,
        expected_tools=expected_tools,
    )

    metrics_to_run = [
        TaskCompletionMetric(threshold=T_TASK, **({"model": JUDGE_MODEL} if JUDGE_MODEL else {})),
        StepEfficiencyMetric(threshold=T_STEP, **({"model": JUDGE_MODEL} if JUDGE_MODEL else {})),
        _build_rubric_metric(threshold=T_RUBRIC),
    ]
    if expected_tools:
        metrics_to_run.append(
            ToolCorrectnessMetric(threshold=T_TOOL, **({"model": JUDGE_MODEL} if JUDGE_MODEL else {}))
        )

    recorded_metrics: list[dict[str, Any]] = []
    metric_failures: list[str] = []

    for metric in metrics_to_run:
        metric.measure(test_case)
        score = float(metric.score) if metric.score is not None else 0.0
        passed = score >= float(metric.threshold)
        entry: dict[str, Any] = {
            "name": metric.name,
            "score": round(score, 4),
            "threshold": float(metric.threshold),
            "passed": passed,
            "reason": metric.reason or "",
        }
        if "rubric" in metric.name.lower():
            raw_1_5 = _extract_raw_score_1_5(metric.reason, score)
            if raw_1_5 is not None:
                entry["raw_score_1_5"] = raw_1_5
        recorded_metrics.append(entry)
        if not passed:
            metric_failures.append(f"{metric.name} ({score:.2f} < {metric.threshold}): {metric.reason}")

    gt_failures = [c for c in gt_checks if not c["passed"]]
    overall_passed = (len(metric_failures) == 0) and (len(gt_failures) == 0)
    tokens_obj = trace.get("tokens") if isinstance(trace.get("tokens"), dict) else {}
    total_tokens = int(tokens_obj.get("total_tokens", 0) or 0)

    eval_result = {
        "case_id": case["id"],
        "runtime": runtime,
        "mode": mode,
        "judge_model": JUDGE_MODEL or "default",
        "passed": overall_passed,
        "total_tokens": total_tokens,
        "ground_truth_checks": gt_checks,
        "metrics": recorded_metrics,
    }
    (run_dir / "eval_result.json").write_text(json.dumps(eval_result, ensure_ascii=False, indent=2), encoding="utf-8")

    assert overall_passed, (
        f"[{runtime}/{mode}/{case['id']}] Eval failed | "
        f"GT failures: {gt_failures} | Metric failures: {' ; '.join(metric_failures)}"
    )
