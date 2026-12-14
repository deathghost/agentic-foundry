from __future__ import annotations

from pathlib import Path
from typing import Any
import yaml


def load_eval_model_config(repo_root: Path) -> dict[str, Any]:
    cfg_path = repo_root / "model-tiers.yaml"
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    runtimes_cfg = data.get("runtimes", {})
    eval_cfg = data.get("eval", {})
    runner_cfg = eval_cfg.get("eval_runner", {})
    judge_cfg = eval_cfg.get("eval_judge", {})

    resolved_runners: dict[str, dict[str, Any]] = {}
    for rt, rt_spec in runner_cfg.get("per_runtime", {}).items():
        tier = rt_spec.get("tier") or runner_cfg.get("default_tier", "balance")
        tiers_map = runtimes_cfg.get(rt, {}).get("tiers", {})
        model_name = rt_spec.get("override_model") or tiers_map.get(tier, {}).get("model", "")
        resolved_runners[rt] = {
            "tier": tier,
            "model": model_name,
            "max_turns": rt_spec.get("max_turns", 12),
        }

    return {
        "runners": resolved_runners,
        "guardrails": runner_cfg.get("guardrails", {}),
        "judge": judge_cfg.get("primary", {}),
        "cross_judge": judge_cfg.get("fallback_or_cross_judge", {}),
        "thresholds": judge_cfg.get("thresholds", {}),
    }
