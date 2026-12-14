from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from evals.harness.schema import (
    RunMode,
    RuntimeName,
    TokenUsage,
    ToolCallRecord,
    UnifiedRunTrace,
    read_jsonl,
)


def _extract_skill_hint(text: str, skill_name: str) -> bool:
    if not text or not skill_name:
        return False
    pattern = rf"(?:skill[:/\s\"']+|/){re.escape(skill_name)}\b"
    return bool(re.search(pattern, text, flags=re.IGNORECASE))


class ClaudeAdapter:
    def adapt(self, run_dir: Path, case_id: str, skill_name: str, mode: RunMode) -> UnifiedRunTrace:
        trace = UnifiedRunTrace(runtime="claude", mode=mode, case_id=case_id, skill_name=skill_name)
        events = read_jsonl(run_dir / "session.jsonl")
        result_file = run_dir / "result.json"
        if result_file.exists():
            try:
                data = json.loads(result_file.read_text(encoding="utf-8", errors="replace"))
                if isinstance(data, dict):
                    events.append({"type": "result_snapshot", **data})
            except json.JSONDecodeError:
                pass

        pending_tools: dict[str, ToolCallRecord] = {}
        assistant_texts: list[str] = []

        for ev in events:
            ev_type = ev.get("type", "")
            if ev_type in {"assistant", "message"} and isinstance(ev.get("message"), dict):
                content = ev["message"].get("content", [])
                if isinstance(content, list):
                    trace.step_count += 1
                    for block in content:
                        if not isinstance(block, dict):
                            continue
                        btype = block.get("type")
                        if btype == "text":
                            txt = block.get("text", "")
                            if txt:
                                assistant_texts.append(txt)
                        elif btype == "tool_use":
                            tname = str(block.get("name", "unknown_tool"))
                            targs = block.get("input") if isinstance(block.get("input"), dict) else {}
                            tid = str(block.get("id", f"tool_{len(trace.tool_calls) + 1}"))
                            skill_ref = str(targs.get("skill") or targs.get("name") or "") or None
                            rec = ToolCallRecord(name=tname, args=targs, skill_ref=skill_ref)
                            trace.tool_calls.append(rec)
                            pending_tools[tid] = rec
                            if tname.lower() == "skill" and (skill_ref == skill_name or not skill_ref):
                                trace.skill_triggered = True
                            elif _extract_skill_hint(json.dumps(targs, ensure_ascii=False), skill_name):
                                trace.skill_triggered = True
            elif ev_type == "user" and isinstance(ev.get("message"), dict):
                content = ev["message"].get("content", [])
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "tool_result":
                            tid = str(block.get("tool_use_id", ""))
                            is_err = bool(block.get("is_error", False))
                            if tid in pending_tools:
                                pending_tools[tid].output = block.get("content")
                                pending_tools[tid].is_error = is_err
                            if is_err:
                                trace.error_tool_count += 1
            elif ev_type in {"hook", "subagent"}:
                if _extract_skill_hint(json.dumps(ev, ensure_ascii=False), skill_name):
                    trace.skill_triggered = True
            elif ev_type == "result_snapshot":
                if isinstance(ev.get("result"), str) and ev["result"].strip():
                    assistant_texts.append(ev["result"].strip())
                usage = ev.get("usage") if isinstance(ev.get("usage"), dict) else {}
                trace.tokens.input_tokens += int(usage.get("input_tokens", 0) or 0)
                trace.tokens.output_tokens += int(usage.get("output_tokens", 0) or 0)
                trace.tokens.cached_tokens += int(
                    (usage.get("cache_read_input_tokens", 0) or 0)
                    + (usage.get("cache_creation_input_tokens", 0) or 0)
                )

        if not trace.final_output:
            stdout_fallback = run_dir / "stdout.txt"
            if assistant_texts:
                trace.final_output = assistant_texts[-1].strip()
            elif stdout_fallback.exists():
                trace.final_output = stdout_fallback.read_text(encoding="utf-8", errors="replace").strip()

        if not trace.skill_triggered and _extract_skill_hint(trace.final_output, skill_name):
            trace.skill_triggered = True

        trace.trajectory_summary = [
            {"tool": t.name, "is_error": t.is_error, "skill_ref": t.skill_ref} for t in trace.tool_calls
        ]
        return trace


class OpenCodeAdapter:
    def adapt(self, run_dir: Path, case_id: str, skill_name: str, mode: RunMode) -> UnifiedRunTrace:
        trace = UnifiedRunTrace(runtime="opencode", mode=mode, case_id=case_id, skill_name=skill_name)
        for ev in read_jsonl(run_dir / "events.jsonl"):
            ev_type = str(ev.get("type", ""))
            if ev_type in {"step_start", "turn_start", "assistant_turn"}:
                trace.step_count += 1
            elif ev_type in {"tool_call", "tool.execute"}:
                tname = str(ev.get("tool") or ev.get("name") or "unknown_tool")
                targs = ev.get("args") if isinstance(ev.get("args"), dict) else {}
                is_err = bool(ev.get("error") or ev.get("is_error", False))
                skill_ref = str(targs.get("skill") or ev.get("skill") or "") or None
                trace.tool_calls.append(
                    ToolCallRecord(name=tname, args=targs, output=ev.get("output") or ev.get("result"), is_error=is_err, skill_ref=skill_ref)
                )
                if is_err:
                    trace.error_tool_count += 1
                if "skill" in tname.lower() or _extract_skill_hint(json.dumps(ev, ensure_ascii=False), skill_name):
                    trace.skill_triggered = True
            elif ev_type in {"message", "assistant_message", "final"}:
                role = ev.get("role", "assistant")
                txt = ev.get("text") or ev.get("content")
                if role == "assistant" and isinstance(txt, str) and txt.strip():
                    trace.final_output = txt.strip()
                usage = ev.get("usage") or ev.get("tokens")
                if isinstance(usage, dict):
                    trace.tokens.input_tokens += int(usage.get("input", usage.get("input_tokens", 0)) or 0)
                    trace.tokens.output_tokens += int(usage.get("output", usage.get("output_tokens", 0)) or 0)
                    trace.tokens.cached_tokens += int(usage.get("cached", usage.get("cache_read", 0)) or 0)

        if not trace.final_output and (run_dir / "output.txt").exists():
            trace.final_output = (run_dir / "output.txt").read_text(encoding="utf-8", errors="replace").strip()
        if trace.step_count == 0 and trace.tool_calls:
            trace.step_count = len(trace.tool_calls)
        trace.trajectory_summary = [
            {"tool": t.name, "is_error": t.is_error, "skill_ref": t.skill_ref} for t in trace.tool_calls
        ]
        return trace


class CodexAdapter:
    def adapt(self, run_dir: Path, case_id: str, skill_name: str, mode: RunMode) -> UnifiedRunTrace:
        trace = UnifiedRunTrace(runtime="codex", mode=mode, case_id=case_id, skill_name=skill_name)
        events = read_jsonl(run_dir / "codex-events.jsonl") or read_jsonl(run_dir / "events.jsonl")
        for ev in events:
            ev_type = str(ev.get("type", ""))
            if ev_type in {"turn.started", "response.created", "step"}:
                trace.step_count += 1
            elif ev_type in {"exec_command", "command_execution", "mcp_tool_call", "function_call"}:
                tname = str(ev.get("name") or ev.get("tool_name") or ev_type)
                targs = ev.get("arguments") if isinstance(ev.get("arguments"), dict) else {}
                if not targs and "command" in ev:
                    targs = {"command": ev["command"]}
                exit_code = ev.get("exit_code")
                is_err = bool(ev.get("error") or (isinstance(exit_code, int) and exit_code != 0))
                trace.tool_calls.append(
                    ToolCallRecord(name=tname, args=targs, output=ev.get("output") or ev.get("aggregated_output"), is_error=is_err)
                )
                if is_err:
                    trace.error_tool_count += 1
                if _extract_skill_hint(json.dumps(targs, ensure_ascii=False), skill_name):
                    trace.skill_triggered = True
            elif ev_type in {"agent_message", "message.completed", "task_complete"}:
                msg = ev.get("msg") if isinstance(ev.get("msg"), dict) else ev
                txt = msg.get("message") or msg.get("text") or ev.get("last_agent_message")
                if isinstance(txt, str) and txt.strip():
                    trace.final_output = txt.strip()
                if _extract_skill_hint(str(txt or ""), skill_name):
                    trace.skill_triggered = True
            elif ev_type in {"token_count", "turn.completed"}:
                usage = ev.get("usage") or ev.get("info", {}).get("total_token_usage") or {}
                if isinstance(usage, dict):
                    trace.tokens.input_tokens = max(trace.tokens.input_tokens, int(usage.get("input_tokens", 0) or 0))
                    trace.tokens.output_tokens = max(trace.tokens.output_tokens, int(usage.get("output_tokens", 0) or 0))
                    trace.tokens.cached_tokens = max(
                        trace.tokens.cached_tokens,
                        int(usage.get("cached_input_tokens", usage.get("cached_tokens", 0)) or 0),
                    )

        if not trace.final_output and (run_dir / "last_message.txt").exists():
            trace.final_output = (run_dir / "last_message.txt").read_text(encoding="utf-8", errors="replace").strip()
        if trace.step_count == 0 and trace.tool_calls:
            trace.step_count = len(trace.tool_calls)
        trace.trajectory_summary = [
            {"tool": t.name, "is_error": t.is_error, "skill_ref": t.skill_ref} for t in trace.tool_calls
        ]
        return trace


class AntigravityAdapter:
    def adapt(self, run_dir: Path, case_id: str, skill_name: str, mode: RunMode) -> UnifiedRunTrace:
        trace = UnifiedRunTrace(runtime="antigravity", mode=mode, case_id=case_id, skill_name=skill_name)
        events = read_jsonl(run_dir / "agy-trace.jsonl")
        summary_file = run_dir / "run_summary.json"
        if summary_file.exists():
            try:
                summary = json.loads(summary_file.read_text(encoding="utf-8", errors="replace"))
                if isinstance(summary, dict):
                    trace.raw_metadata["summary"] = summary
                    if isinstance(summary.get("final_output"), str) and summary["final_output"].strip():
                        trace.final_output = summary["final_output"].strip()
                    if isinstance(summary.get("skill_triggered"), bool):
                        trace.skill_triggered = summary["skill_triggered"]
                    usage = summary.get("usage") if isinstance(summary.get("usage"), dict) else {}
                    trace.tokens = TokenUsage(
                        input_tokens=int(usage.get("input_tokens", 0) or 0),
                        output_tokens=int(usage.get("output_tokens", 0) or 0),
                        cached_tokens=int(usage.get("cached_tokens", 0) or 0),
                        total_tokens=int(usage.get("total_tokens", 0) or 0),
                    )
            except json.JSONDecodeError:
                pass

        for ev in events:
            ev_type = str(ev.get("type", ev.get("event", "")))
            if ev_type in {"step", "plan_step", "action_start"}:
                trace.step_count += 1
            elif ev_type in {"tool", "tool_call", "action"}:
                tname = str(ev.get("tool") or ev.get("name") or ev.get("action_type") or "unknown_tool")
                targs = ev.get("args") if isinstance(ev.get("args"), dict) else ev.get("input", {})
                if not isinstance(targs, dict):
                    targs = {}
                is_err = bool(ev.get("error") or ev.get("status") == "error")
                skill_ref = str(ev.get("skill") or targs.get("skill") or "") or None
                trace.tool_calls.append(
                    ToolCallRecord(name=tname, args=targs, output=ev.get("output"), is_error=is_err, skill_ref=skill_ref)
                )
                if is_err:
                    trace.error_tool_count += 1
                if skill_ref == skill_name or _extract_skill_hint(json.dumps(ev, ensure_ascii=False), skill_name):
                    trace.skill_triggered = True
            elif ev_type in {"response", "final_output", "assistant"}:
                txt = ev.get("text") or ev.get("content") or ev.get("output")
                if isinstance(txt, str) and txt.strip():
                    trace.final_output = txt.strip()

        if not trace.final_output and (run_dir / "response.md").exists():
            trace.final_output = (run_dir / "response.md").read_text(encoding="utf-8", errors="replace").strip()
        if trace.step_count == 0 and trace.tool_calls:
            trace.step_count = len(trace.tool_calls)
        trace.trajectory_summary = [
            {"tool": t.name, "is_error": t.is_error, "skill_ref": t.skill_ref} for t in trace.tool_calls
        ]
        return trace


ADAPTERS: dict[RuntimeName, Any] = {
    "claude": ClaudeAdapter(),
    "opencode": OpenCodeAdapter(),
    "codex": CodexAdapter(),
    "antigravity": AntigravityAdapter(),
}


def normalize_run(runtime: RuntimeName, run_dir: Path, case_id: str, skill_name: str, mode: RunMode) -> UnifiedRunTrace:
    return ADAPTERS[runtime].adapt(run_dir=run_dir, case_id=case_id, skill_name=skill_name, mode=mode)
