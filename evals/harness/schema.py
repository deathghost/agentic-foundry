from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

RuntimeName = Literal["claude", "opencode", "codex", "antigravity"]
RunMode = Literal["with_skill", "without_skill"]


@dataclass
class ToolCallRecord:
    name: str
    args: dict[str, Any] = field(default_factory=dict)
    output: Any = None
    is_error: bool = False
    skill_ref: str | None = None


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    total_tokens: int = 0

    def normalized_total(self) -> int:
        if self.total_tokens > 0:
            return self.total_tokens
        return self.input_tokens + self.output_tokens + self.cached_tokens


@dataclass
class UnifiedRunTrace:
    runtime: RuntimeName
    mode: RunMode
    case_id: str
    skill_name: str
    skill_triggered: bool = False
    final_output: str = ""
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    step_count: int = 0
    error_tool_count: int = 0
    tokens: TokenUsage = field(default_factory=TokenUsage)
    trajectory_summary: list[dict[str, Any]] = field(default_factory=list)
    raw_metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "runtime": self.runtime,
            "mode": self.mode,
            "case_id": self.case_id,
            "skill_name": self.skill_name,
            "skill_triggered": self.skill_triggered,
            "final_output": self.final_output,
            "tool_calls": [
                {
                    "name": t.name,
                    "args": t.args,
                    "output": t.output,
                    "is_error": t.is_error,
                    "skill_ref": t.skill_ref,
                }
                for t in self.tool_calls
            ],
            "step_count": self.step_count,
            "error_tool_count": self.error_tool_count,
            "tokens": {
                "input_tokens": self.tokens.input_tokens,
                "output_tokens": self.tokens.output_tokens,
                "cached_tokens": self.tokens.cached_tokens,
                "total_tokens": self.tokens.normalized_total(),
            },
            "trajectory_summary": self.trajectory_summary,
            "raw_metadata": self.raw_metadata,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.exists():
        return records
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                records.append(obj)
        except json.JSONDecodeError:
            records.append({"type": "raw_line", "text": line})
    return records
