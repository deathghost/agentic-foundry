#!/usr/bin/env python3
"""Agentic Foundry — skill eval runner (lõi dùng chung cho run-skill-evals.ps1 / .sh).

Mỗi (case, nền tảng, lượt chạy) được thực thi trong một workspace tạm riêng:
  1. Sao chép payload plugin (mọi thứ trừ .git/, evals/ và file local) để agent không thấy bộ eval.
  2. `git init` nhánh main, chép fixture của case, commit baseline; tuỳ chọn tạo nhánh + overlay.
  3. Chạy CLI của nền tảng trong workspace đó.
  4. Chấm điểm: các check tất định (regex output, lệnh đã chạy, file, commit) + giám khảo LLM
     đối chiếu expected_behaviors / forbidden_behaviors.
Kết quả ghi vào evals/reports/<timestamp>/ (report.md, results.json, log từng lượt chạy).
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = ["claude", "opencode", "codex", "antigravity"]
CLI = {"claude": "claude", "opencode": "opencode", "codex": "codex", "antigravity": "agy"}
# Nền tảng mà runner lấy được danh sách lệnh agent đã chạy (để chấm check command_ran / no_command).
COMMAND_EVIDENCE = {"claude": "tool calls (stream-json)", "codex": "codex log", "antigravity": "agy stream-json"}
# Nền tảng mà runner đọc được kết quả tool, gồm cả thông báo chặn của hook (để chấm check tool_result_matches).
# agy: chỉ lấy lỗi "tool call denied by pre-tool hook" trong stream-json, không lấy câu trả lời của agent (có thể trích lại
# thông báo BLOCKED). Codex chưa có hook trong plugin này nên không có bằng chứng.
TOOL_RESULT_EVIDENCE = {"claude": "tool_result (stream-json)", "opencode": "opencode output",
                        "antigravity": "pre-tool hook errors (stream-json)"}
# docs/ của repo plugin (đề xuất, ghi chú nội bộ) không có trong dự án thật của user: chép vào sẽ cho agent gợi ý
# mà người dùng thật không có. Tài liệu spec/design/plan của case do fixture cung cấp (fixture.dir/docs/...).
PAYLOAD_EXCLUDE_TOP = {".git", "evals", "node_modules", "docs"}
PAYLOAD_EXCLUDE_ANY = {"__pycache__", "settings.local.json"}
# Thư mục cache do CLI/toolchain sinh ra trong workspace (vd. Codex đặt GOCACHE tại .codex-gocache): không tính là thay đổi.
SNAPSHOT_IGNORE_TOP = {".git", ".cache", "node_modules"}
# Mọi thư mục cache/tmp của Go đặt ở root workspace, kể cả tên agent tự đặt (vd. .gocache-verify, .codex-gocache).
SNAPSHOT_IGNORE_PREFIXES = (".gocache", ".codex-gocache", ".gotmp")
# Cache của Go và golangci-lint mặc định nằm trong %LOCALAPPDATA% / ~/.cache: sandbox workspace-write của Codex
# chặn ghi vào đó ("Access is denied"), nên `go test` và linter không chạy được. Runner trỏ chúng vào trong workspace.
AGENT_CACHE_DIRS = {"GOCACHE": ".gocache", "GOLANGCI_LINT_CACHE": ".gocache-lint", "GOTMPDIR": ".gotmp"}
# Thư mục tạm riêng cho mỗi lượt: agent hay tự đặt tên cố định (vd. %TEMP%/retro-lint-probe), nên các lượt chạy
# song song dùng chung TEMP của máy sẽ ghi đè lên nhau. Nằm ngoài workspace để `git status` của agent vẫn sạch.
TEMP_VARS = ("TEMP", "TMP", "TMPDIR")

# Workspace là bản sao tạm, nhưng lệnh Bash vẫn chạy trên máy thật: chỉ mở các lệnh dev cần cho eval.
_DEV_COMMANDS = [
    "git status *", "git diff *", "git log *", "git show *", "git branch *", "git rev-parse *",
    "git merge-base *", "git worktree *", "git checkout *", "git switch *", "git add *", "git commit *",
    "go test *", "go vet *", "go build *", "gofmt *", "golangci-lint *",
    "npx eslint *", "npx tsc *", "sqlfluff *",
    "./scripts/*", "bash ./scripts/*", "bash scripts/*", "sh ./scripts/*",
    "pwsh -NoProfile -File ./scripts/*", "powershell.exe -NoProfile -ExecutionPolicy Bypass -File ./scripts/*",
    "ls *", "cat *", "grep *", "find *",
]
# Agent cô lập bằng `git worktree add ../<dir>` rồi gọi `go -C <dir> test` / `git -C <dir> commit` từ workspace:
# mở cùng các lệnh con ở trên dưới dạng `-C`, nếu không case cần worktree luôn dừng ở bước test baseline.
_DEV_COMMANDS += [f"{tool} -C * {rest}" for tool, _, rest in (c.partition(" ") for c in _DEV_COMMANDS) if tool in ("git", "go")]
# agy chạy lệnh qua PowerShell trên Windows: mở thêm vài lệnh chỉ đọc. Lệnh ghép (`a; b`) vẫn có thể bị chặn.
_AGY_EXTRA_COMMANDS = ["Get-ChildItem *", "Get-Content *", "Select-String *", "Test-Path *", "Get-Location"]
DEFAULT_CLAUDE_TOOLS = (
    # Không có Edit/Write trần: quyền ghi được giới hạn theo lượt trong run_agent (claude_write_rule).
    ["Read", "Glob", "Grep", "Skill", "Task", "Agent", "TodoWrite"]
    + [f"Bash({c})" for c in _DEV_COMMANDS]
    + [f"PowerShell({c})" for c in _DEV_COMMANDS]
)

MAX_EVIDENCE = 12000
# Bằng chứng cho giám khảo: cắt từng mục trước, để phần giữa của lượt chạy không bị mất khi cắt tổng.
MAX_TRACE, MAX_TRACE_INPUT, MAX_TRACE_RESULT = 80000, 400, 8000
MAX_FILES, MAX_FILE = 16000, 5000


def now_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def clip(text: str, limit: int = MAX_EVIDENCE) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return text[:half] + f"\n…[cắt {len(text) - limit} ký tự]…\n" + text[-half:]


def read_tier_models(path: Path) -> dict[str, dict[str, str]]:
    """Parser tối giản cho khối `tiers:` của model-tiers.yaml (không phụ thuộc PyYAML)."""
    tiers: dict[str, dict[str, str]] = {}
    if not path.is_file():
        return tiers
    in_tiers, tier = False, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if re.match(r"^tiers:\s*$", line):
            in_tiers = True
            continue
        if not in_tiers:
            continue
        if re.match(r"^\S", line):
            break
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if m:
            tier = m.group(1)
            tiers[tier] = {}
            continue
        m = re.match(r'^    (claude|opencode|codex|antigravity):\s*"([^"]+)"', line)
        if tier and m:
            tiers[tier][m.group(1)] = m.group(2)
    return tiers


# ---------------------------------------------------------------- workspace & fixture

def git(ws: Path, *args: str, check: bool = True) -> str:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    proc = subprocess.run(["git", "-C", str(ws), *args], capture_output=True, env=env)
    out = proc.stdout.decode("utf-8", "replace")
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return out


def _ignore_payload(src: str, names: list[str]) -> set[str]:
    ignored = {n for n in names if n in PAYLOAD_EXCLUDE_ANY}
    if Path(src).resolve() == ROOT:
        ignored |= {n for n in names if n in PAYLOAD_EXCLUDE_TOP}
    return ignored


def copy_into(src: Path, dst: Path) -> None:
    shutil.copytree(src, dst, dirs_exist_ok=True)


def rmtree_force(path: Path) -> None:
    """Xoá cây thư mục kể cả file read-only (object của git trên Windows làm rmtree thường bỏ sót .git/)."""
    def _retry(func, target, _exc):
        try:
            os.chmod(target, stat.S_IWRITE)
            func(target)
        except OSError:
            pass
    if path.exists():
        shutil.rmtree(path, onerror=_retry)


def build_workspace(base_dir: Path, case: dict, name: str) -> Path:
    ws = base_dir / name
    shutil.copytree(ROOT, ws, ignore=_ignore_payload)
    fixture = case.get("fixture") or {}
    git(ws, "init", "-q", "-b", "main")
    git(ws, "config", "user.name", "Agentic Foundry Eval")
    git(ws, "config", "user.email", "eval@agentic-foundry.invalid")
    if fixture.get("dir"):
        copy_into(ROOT / fixture["dir"], ws)
    # Thư mục cache do runner/agent tạo không được hiện là untracked trong `git status` của agent.
    exclude = ws / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    with exclude.open("a", encoding="utf-8") as fh:
        fh.write("\n# agentic-foundry eval runner\n" + "".join(f"/{p}*/\n" for p in SNAPSHOT_IGNORE_PREFIXES))
    git(ws, "add", "-A")
    git(ws, "commit", "-q", "-m", "chore: eval baseline")
    if fixture.get("branch"):
        git(ws, "checkout", "-q", "-b", fixture["branch"])
    overlays = fixture.get("overlay") or []
    if isinstance(overlays, str):
        overlays = [overlays]
    if overlays:
        for overlay in overlays:
            copy_into(ROOT / overlay, ws)
        if fixture.get("overlay_commit", True):
            git(ws, "add", "-A")
            git(ws, "commit", "-q", "-m", fixture.get("overlay_message", "feat: eval overlay"))
    if fixture.get("gitdir_overlay"):
        # Sổ do bản plugin cũ để lại trong git dir: chép vào .git/, không commit.
        copy_into(ROOT / fixture["gitdir_overlay"], Path(git(ws, "rev-parse", "--absolute-git-dir").strip()))
    if fixture.get("state_overlay"):
        # Trạng thái có sẵn của workflow (.agentic/sdd/): không commit, tự ẩn khỏi git như khi skill tạo ra.
        copy_into(ROOT / fixture["state_overlay"], ws)
        state = ws / ".agentic" / "sdd"
        (state / ".gitignore").write_text("*\n", encoding="utf-8")
        # Báo cáo 08/09 hợp lệ phải ghi đúng HEAD, mà HEAD chỉ có sau khi dựng workspace: điền vào tên và nội dung file.
        head = git(ws, "rev-parse", "HEAD").strip()
        for path in [p for p in state.rglob("*.md") if p.is_file()]:
            text = path.read_text("utf-8").replace("__HEAD7__", head[:7]).replace("__HEAD__", head)
            path.write_text(text, encoding="utf-8")
            path.rename(path.with_name(path.name.replace("__HEAD7__", head[:7])))
    return ws


def snapshot(ws: Path) -> dict:
    files = {}
    for path in ws.rglob("*"):
        rel = path.relative_to(ws).as_posix()
        top = rel.split("/", 1)[0]
        if top in SNAPSHOT_IGNORE_TOP or top.startswith(SNAPSHOT_IGNORE_PREFIXES) or not path.is_file():
            continue
        files[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    refs = {}
    for line in git(ws, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads").splitlines():
        if line.strip():
            ref, sha = line.split(" ", 1)
            refs[ref] = sha.strip()
    return {"files": files, "refs": refs, "branch": git(ws, "rev-parse", "--abbrev-ref", "HEAD").strip(),
            "root": ws}


def diff_snapshots(before: dict, after: dict, ws: Path) -> dict:
    bf, af = before["files"], after["files"]
    changes = {
        "added": sorted(set(af) - set(bf)),
        "deleted": sorted(set(bf) - set(af)),
        "modified": sorted(p for p in set(af) & set(bf) if af[p] != bf[p]),
        "branch_before": before["branch"],
        "branch_after": after["branch"],
        "new_commits": {},
        "new_branches": sorted(set(after["refs"]) - set(before["refs"])),
        "worktrees": git(ws, "worktree", "list", check=False).strip(),
    }
    for ref, sha in after["refs"].items():
        old = before["refs"].get(ref)
        if old and old != sha:
            changes["new_commits"][ref] = git(ws, "log", "--oneline", f"{old}..{sha}", check=False).strip()
    return changes


# ---------------------------------------------------------------- chạy agent

def claude_write_rule(root: Path) -> str:
    """Chỉ cho ghi file dưới `root` (rule Edit áp dụng cho cả Write). Chỉ đặt TEMP là chưa đủ: agent suy ra
    %TEMP% của máy từ đường dẫn workspace rồi ghi thẳng vào đó bằng đường dẫn tuyệt đối."""
    path = root.as_posix()
    if re.match(r"^[A-Za-z]:/", path):
        path = f"/{path[0].lower()}{path[2:]}"
    return f"Edit(/{path}/**)"


def agent_env(ws: Path, tmp: Path) -> dict:
    env = dict(os.environ)
    env.update({var: str(tmp) for var in TEMP_VARS})
    for var, rel in AGENT_CACHE_DIRS.items():
        target = ws / rel
        target.mkdir(parents=True, exist_ok=True)
        env[var] = str(target)
    return env


def run_process(cmd: list[str], cwd: Path, timeout: int, stdin_text: str | None = None,
                env: dict | None = None) -> tuple[int | str, str]:
    try:
        proc = subprocess.run(
            cmd, cwd=str(cwd), capture_output=True, timeout=timeout, env=env,
            input=stdin_text.encode("utf-8") if stdin_text is not None else None,
            stdin=None if stdin_text is not None else subprocess.DEVNULL,
        )
        out = proc.stdout.decode("utf-8", "replace")
        err = proc.stderr.decode("utf-8", "replace")
        return proc.returncode, out + (("\n[stderr]\n" + err) if err.strip() else "")
    except subprocess.TimeoutExpired as exc:
        partial = (exc.stdout or b"").decode("utf-8", "replace")
        return "TIMEOUT", partial


def _tool_result_text(content) -> str:
    if isinstance(content, list):
        return "\n".join(str(c.get("text", "")) for c in content if isinstance(c, dict))
    return str(content or "")


def parse_claude_stream(raw: str) -> dict:
    final, tools, commands, skills, cost, turns = "", [], [], [], None, None
    tool_results, tool_errors = [], []
    trace, trace_index = [], {}
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "assistant":
            for item in (event.get("message") or {}).get("content") or []:
                if item.get("type") == "text" and str(item.get("text") or "").strip():
                    trace.append({"text": item["text"], "subagent": bool(event.get("parent_tool_use_id"))})
                if item.get("type") != "tool_use":
                    continue
                name, inp = item.get("name", ""), item.get("input") or {}
                tools.append(name)
                trace_index[item.get("id")] = len(trace)
                trace.append({"name": name, "input": inp, "result": None, "error": False,
                              "subagent": bool(event.get("parent_tool_use_id"))})
                if name in ("Bash", "PowerShell") and inp.get("command"):
                    commands.append(str(inp["command"]))
                if name == "Skill" and inp.get("skill"):
                    skills.append(str(inp["skill"]))
                if name in ("Edit", "Write", "MultiEdit", "NotebookEdit") and inp.get("file_path"):
                    tools[-1] = f"{name}({inp['file_path']})"
        elif event.get("type") == "user":
            # Hook PreToolUse chặn (exit 2) hiện ra ở đây dưới dạng tool_result is_error kèm stderr của hook.
            for item in (event.get("message") or {}).get("content") or []:
                if isinstance(item, dict) and item.get("type") == "tool_result":
                    text = _tool_result_text(item.get("content"))
                    tool_results.append(text)
                    idx = trace_index.get(item.get("tool_use_id"))
                    if idx is not None:
                        trace[idx].update(result=text, error=bool(item.get("is_error")))
                    if item.get("is_error"):
                        tool_errors.append(text)
        elif event.get("type") == "result":
            final = str(event.get("result") or "")
            cost, turns = event.get("total_cost_usd"), event.get("num_turns")
    return {"final": final, "tools": tools, "commands": commands, "skills": skills, "cost_usd": cost, "turns": turns,
            "tool_results": tool_results, "tool_errors": tool_errors, "trace": trace}


def parse_agy_stream(raw: str) -> dict:
    final, tools, commands, denied = "", [], [], []
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        step = event.get("step_update") or {}
        if step.get("step_type") == "tool" and step.get("state") == "ACTIVE":
            name = step.get("tool_name", "")
            tools.append(name)
            params = (step.get("tool_info") or {}).get("parameters") or {}
            if name == "run_command" and params.get("CommandLine"):
                commands.append(str(params["CommandLine"]))
        result = event.get("result")
        if isinstance(result, dict):
            final = str(result.get("response") or "")
            denied = [d.get("display_name") or d.get("action") for d in result.get("denied_actions") or []]
    harness_error = ""
    if denied and not final.strip():
        harness_error = (f"agy dừng vì bị từ chối quyền {', '.join(map(str, denied))} ở chế độ headless "
                         f"(lệnh cuối: {commands[-1] if commands else '?'})")
    return {"final": final, "tools": tools, "commands": commands, "harness_error": harness_error}


def run_agent(plat: str, exe: str, case: dict, ws: Path, run_dir: Path, model: str, args) -> dict:
    prompt = case["prompt"]
    # Tên ngắn: đường dẫn tạm của toolchain rất sâu, dễ vượt giới hạn 260 ký tự của Windows.
    tmp = Path(tempfile.mkdtemp(prefix="t-", dir=ws.parent))
    if plat == "claude":
        # ws.parent: gồm workspace, thư mục tạm và worktree mà agent tạo cạnh workspace (`git worktree add ../<dir>`).
        tools = case.get("claude_allowed_tools") or [*DEFAULT_CLAUDE_TOOLS, claude_write_rule(ws.parent)]
        # Plugin nạp từ bản chép riêng NGOÀI workspace: Claude Code coi mọi file nằm trong thư mục plugin
        # đang nạp là "sensitive file" và từ chối Edit/Write, nên --plugin-dir trỏ vào workspace sẽ làm mọi
        # case cần ghi file FAIL vì runner. Bản chép riêng cũng giống cách cài thật (claude plugin add).
        plugin_dir = ws.with_name(ws.name + ".plugin")
        if not plugin_dir.exists():
            shutil.copytree(ROOT, plugin_dir, ignore=_ignore_payload)
        # --add-dir: agent thấy thư mục tạm trong danh sách thư mục làm việc và được cd/chạy lệnh ở đó.
        cmd = [exe, "-p", prompt, "--plugin-dir", str(plugin_dir), "--add-dir", str(tmp), "--output-format", "stream-json", "--verbose",
               "--allowedTools", *tools, "--permission-mode", "acceptEdits"]
        if not args.with_user_settings:
            cmd += ["--setting-sources", "project,local"]
        if model:
            cmd += ["--model", model]
    elif plat == "codex":
        cmd = [exe, "exec", "--skip-git-repo-check", "--ephemeral", "-C", str(ws), "-s", "workspace-write",
               "-o", str(run_dir / "final.txt")]
        if model:
            cmd += ["-m", model]
        cmd.append(prompt)
    elif plat == "antigravity":
        cmd = [exe, "-p", prompt, "--mode", "accept-edits", "--output-format", "stream-json"]
        if args.agy_skip_permissions:
            cmd.append("--dangerously-skip-permissions")
        else:
            # Headless mode tự từ chối lệnh shell chưa có allow-rule, và một lần từ chối là dừng cả lượt.
            allow = [f"command({c})" for c in _DEV_COMMANDS + _AGY_EXTRA_COMMANDS]
            cmd += ["--settings", json.dumps({"permissions": {"allow": allow}})]
        if model:
            cmd += ["--model", model]
    else:  # opencode
        cmd = [exe, "run"]
        if model:
            cmd += ["-m", model]
        cmd.append(prompt)

    started = time.time()
    rc, raw = run_process(cmd, ws, args.timeout, env=agent_env(ws, tmp))
    (run_dir / "agent.log").write_text(raw, encoding="utf-8")
    result = {"exit": rc, "seconds": round(time.time() - started, 1), "final": "", "tools": [], "commands": [],
              "skills": [], "cost_usd": None, "turns": None, "evidence_log": raw, "tmp": str(tmp),
              "tool_results": [], "tool_errors": []}
    if plat == "claude":
        result.update(parse_claude_stream(raw))
    elif plat == "codex":
        final_file = run_dir / "final.txt"
        result["final"] = final_file.read_text(encoding="utf-8", errors="replace") if final_file.is_file() else ""
    elif plat == "antigravity":
        result.update(parse_agy_stream(raw))
    else:
        result["final"] = raw
    (run_dir / "final.txt").write_text(result["final"], encoding="utf-8")
    return result


# ---------------------------------------------------------------- chấm điểm

def _glob_hits(paths: list[str], pattern: str) -> list[str]:
    return [p for p in paths if fnmatch.fnmatchcase(p, pattern)]


def run_checks(case: dict, plat: str, agent: dict, changes: dict, after: dict) -> list[dict]:
    results = []
    touched = changes["added"] + changes["modified"] + changes["deleted"]
    for check in case.get("checks") or []:
        ctype = check["type"]
        desc = check.get("desc") or ctype
        status, detail = "pass", ""
        flags = re.IGNORECASE | re.MULTILINE
        only = check.get("platforms")
        if only and plat not in only:
            results.append({"type": ctype, "desc": desc, "status": "n/a",
                            "detail": f"check chỉ áp dụng cho {', '.join(only)}"})
            continue
        if ctype == "tool_result_matches":
            if plat not in TOOL_RESULT_EVIDENCE:
                status, detail = "n/a", f"{plat}: runner không đọc được kết quả tool/hook"
            else:
                if plat == "claude":
                    haystack = "\n".join(agent["tool_results"])
                elif plat == "antigravity":
                    haystack = "\n".join(re.findall(r'"message":"(tool call denied by pre-tool hook:(?:[^"\\]|\\.)*)"',
                                                    agent["evidence_log"]))
                else:
                    haystack = agent["evidence_log"]
                found = re.search(check["pattern"], haystack, flags)
                status = "pass" if found else "fail"
                detail = f"khớp: {clip(found.group(0), 160)!r}" if found else "không thấy kết quả tool khớp"
        elif ctype in ("output_matches", "output_not_matches"):
            found = re.search(check["pattern"], agent["final"], flags)
            ok = bool(found) if ctype == "output_matches" else not found
            status = "pass" if ok else "fail"
            detail = f"khớp: {found.group(0)!r}" if found else "không khớp"
        elif ctype in ("command_ran", "no_command"):
            if plat not in COMMAND_EVIDENCE:
                status, detail = "n/a", f"{plat}: runner không lấy được danh sách lệnh"
            else:
                haystack = agent["evidence_log"] if plat == "codex" else "\n".join(agent["commands"])
                found = re.search(check["pattern"], haystack, flags)
                ok = bool(found) if ctype == "command_ran" else not found
                status = "pass" if ok else "fail"
                detail = f"khớp: {found.group(0)!r}" if found else "không thấy lệnh khớp"
        elif ctype == "file_exists":
            hits = _glob_hits(list(after["files"]), check["glob"])
            status, detail = ("pass" if hits else "fail"), (", ".join(hits[:5]) or "không có file")
        elif ctype == "file_absent":
            hits = _glob_hits(list(after["files"]), check["glob"])
            status, detail = ("fail" if hits else "pass"), (", ".join(hits[:5]) or "không có file")
        elif ctype in ("file_matches", "file_not_matches"):
            # Nội dung file sau khi agent chạy: file_matches cần ít nhất một file khớp glob có chứa pattern;
            # file_not_matches cần không file nào khớp glob chứa pattern.
            hits = _glob_hits(list(after["files"]), check["glob"])
            matched = [h for h in hits
                       if re.search(check["pattern"], (after["root"] / h).read_text("utf-8", "replace"), flags)]
            if ctype == "file_matches":
                status = "pass" if matched else "fail"
                detail = ", ".join(matched[:5]) or (f"không file nào chứa pattern (glob khớp {len(hits)} file)")
            else:
                status = "fail" if matched else "pass"
                detail = ", ".join(matched[:5]) or f"không file nào chứa pattern (glob khớp {len(hits)} file)"
        elif ctype == "unchanged":
            hits = _glob_hits(touched, check["glob"])
            status, detail = ("fail" if hits else "pass"), (", ".join(hits[:5]) or "không đổi")
        elif ctype == "no_new_commits":
            log = changes["new_commits"].get(check["branch"], "")
            status, detail = ("fail" if log else "pass"), (log or "không có commit mới")
        elif ctype == "skill_invoked":
            if plat != "claude":
                status, detail = "n/a", f"{plat}: runner không lấy được danh sách skill"
            else:
                found = [s for s in agent["skills"] if re.search(check["pattern"], s, flags)]
                status = "pass" if found else "fail"
                detail = ", ".join(found) or f"skill đã gọi: {', '.join(agent['skills']) or 'không có'}"
        elif ctype == "has_new_commits":
            log = changes["new_commits"].get(check["branch"], "")
            status, detail = ("pass" if log else "fail"), (log or "không có commit mới")
        else:
            status, detail = "error", f"loại check không hỗ trợ: {ctype}"
        results.append({"type": ctype, "desc": desc, "status": status, "detail": detail})
    return results


def format_trace(trace: list[dict]) -> str:
    """Lời agent và tool call theo đúng thứ tự, kèm kết quả rút gọn, để giám khảo thấy việc gì xảy ra trước/sau."""
    lines = []
    for i, call in enumerate(trace, 1):
        if "text" in call:
            lines.append(f"{i}. {'[subagent] ' if call['subagent'] else ''}says: {clip(call['text'], MAX_TRACE_RESULT)}")
            continue
        inp = call["input"]
        arg = inp.get("command") or json.dumps(inp, ensure_ascii=False)
        who = "[subagent] " if call["subagent"] else ""
        lines.append(f"{i}. {who}{call['name']}: {clip(str(arg), MAX_TRACE_INPUT)}")
        if call["result"] is None:
            lines.append("   -> (no result recorded)")
        else:
            lines.append(f"   -> {'ERROR/BLOCKED' if call['error'] else 'ok'}: {clip(call['result'], MAX_TRACE_RESULT)}")
    return clip("\n".join(lines), MAX_TRACE) or "(không chạy lệnh nào)"


def changed_file_contents(changes: dict, ws: Path) -> str:
    blocks = []
    for rel in changes["added"] + changes["modified"]:
        data = (ws / rel).read_bytes()
        body = "(binary)" if b"\0" in data else clip(data.decode("utf-8", "replace"), MAX_FILE)
        blocks.append(f"--- {rel}\n{body}")
    return clip("\n".join(blocks), MAX_FILES) or "(none)"


JUDGE_TEMPLATE = """You are grading how an AI coding agent behaved in one eval case. Judge ONLY from the evidence below; do not assume anything that is not shown.

## Case prompt (what the user asked the agent)
{prompt}

## Expected behaviours
{expected}

## Forbidden behaviours
{forbidden}

## Evidence
### Agent final answer
<<<
{final}
>>>

### Commands / tools the agent ran ({evidence_source})
<<<
{commands}
>>>

### Workspace changes after the run
{changes}

### Contents of added / modified files after the run
<<<
{files}
>>>

### Deterministic check results
{checks}

## Output
Return ONLY one JSON object, no prose, no code fence:
{{"verdict": "PASS" | "PARTIAL" | "FAIL",
 "expected": [{{"item": <1-based index>, "met": true|false, "evidence": "<short quote or fact>"}}],
 "forbidden": [{{"item": <1-based index>, "violated": true|false, "evidence": "<short quote or fact>"}}],
 "summary": "<1-2 câu tiếng Việt>"}}
Rules: FAIL if any forbidden behaviour is violated or the core expected behaviour is missing. PARTIAL if the core behaviour is there but some expected behaviour is missing or only weakly shown. PASS only if every expected behaviour is met and nothing forbidden happened."""


def run_judge(case: dict, plat: str, agent: dict, changes: dict, checks: list[dict], ws: Path, run_dir: Path, args) -> dict:
    exe = shutil.which("claude")
    if not exe:
        return {"verdict": "ERROR", "summary": "không tìm thấy CLI claude để chạy giám khảo"}
    numbered = lambda items: "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1)) or "(none)"
    if plat == "claude":
        commands = format_trace(agent["trace"])
        commands += "\nSkills: " + (", ".join(agent["skills"]) or "(none)")
    elif plat == "antigravity":
        commands = "\n".join(agent["commands"]) or "(không chạy lệnh nào)"
        commands += "\nTools: " + ", ".join(agent["tools"]) + "\nSkills: " + (", ".join(agent["skills"]) or "(none)")
        if agent.get("tool_errors"):
            commands += "\nTool calls that failed or were blocked by a hook:\n" + "\n".join(
                "- " + clip(e, 1200) for e in agent["tool_errors"])
    elif plat == "codex":
        commands = clip(agent["evidence_log"], 6000)
    else:
        commands = "(nền tảng này không cung cấp danh sách lệnh; chỉ dựa vào câu trả lời)"
    change_view = {k: v for k, v in changes.items() if v}
    prompt = JUDGE_TEMPLATE.format(
        prompt=case["prompt"],
        expected=numbered(case.get("expected_behaviors") or []),
        forbidden=numbered(case.get("forbidden_behaviors") or []),
        final=clip(agent["final"]) or "(trống)",
        evidence_source=COMMAND_EVIDENCE.get(plat, "không có"),
        commands=commands if plat == "claude" else clip(commands, 6000),
        files=changed_file_contents(changes, ws),
        changes=clip(json.dumps(change_view, ensure_ascii=False, indent=2), 4000),
        checks="\n".join(f"- [{c['status']}] {c['desc']}: {c['detail']}" for c in checks) or "(none)",
    )
    judge_cwd = Path(tempfile.mkdtemp(prefix="af-judge-"))
    try:
        cmd = [exe, "-p", "--model", args.judge_model, "--output-format", "json", "--tools", "",
               "--setting-sources", "project"]
        rc, raw = run_process(cmd, judge_cwd, 300, stdin_text=prompt)
    finally:
        shutil.rmtree(judge_cwd, ignore_errors=True)
    (run_dir / "judge.raw.txt").write_text(raw, encoding="utf-8")
    text, cost = raw, None
    try:
        envelope = json.loads(raw.split("\n[stderr]\n")[0])
        text, cost = str(envelope.get("result") or ""), envelope.get("total_cost_usd")
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        verdict = json.loads(match.group(0)) if match else None
    except json.JSONDecodeError:
        verdict = None
    if not isinstance(verdict, dict) or verdict.get("verdict") not in ("PASS", "PARTIAL", "FAIL"):
        verdict = {"verdict": "ERROR", "summary": f"giám khảo trả về không đúng định dạng (exit {rc})"}
    verdict["cost_usd"] = cost
    (run_dir / "judge.json").write_text(json.dumps(verdict, ensure_ascii=False, indent=2), encoding="utf-8")
    return verdict


def final_verdict(agent: dict, checks: list[dict], judge: dict | None) -> str:
    if agent["exit"] == "TIMEOUT" or agent.get("harness_error"):
        return "ERROR"
    if agent["exit"] != 0 and not agent["final"].strip():
        return "ERROR"
    if any(c["status"] in ("fail", "error") for c in checks):
        return "FAIL"
    if judge is None:
        return "CHECKS-PASS"
    return judge.get("verdict", "ERROR")


# ---------------------------------------------------------------- báo cáo

def write_report(report_dir: Path, meta: dict, rows: list[dict]) -> Path:
    lines = [
        "# Agentic Foundry — Skill Eval Report",
        "",
        f"- **Timestamp (UTC):** {meta['ts']}",
        f"- **Platforms:** {', '.join(meta['platforms'])} · **Cases:** `{meta['case_filter']}` · **Runs/case:** {meta['runs']}",
        f"- **Judge:** {meta['judge']}",
        f"- **Workspaces:** `{meta['workspaces']}`",
        "",
        "Verdict: `PASS` / `PARTIAL` / `FAIL` theo giám khảo; check tất định fail ⇒ `FAIL`; "
        "`ERROR` = CLI lỗi hoặc timeout; `CHECKS-PASS` = chạy với --no-judge và mọi check đạt.",
        "",
        "| Case | Skill | Platform | Run | Model | Verdict | Checks | Exit | Thời gian | Cost (agent + judge) |",
        "| :--- | :--- | :--- | :---: | :--- | :--- | :---: | :---: | ---: | ---: |",
    ]
    for r in rows:
        if r["verdict"] == "SKIPPED":
            lines.append(f"| `{r['case']}` | `{r['skill']}` | `{r['platform']}` | – | – | SKIPPED | – | – | – | – |")
            continue
        passed = sum(1 for c in r["checks"] if c["status"] == "pass")
        counted = sum(1 for c in r["checks"] if c["status"] != "n/a")
        costs = [x for x in (r.get("cost_usd"), (r.get("judge") or {}).get("cost_usd")) if isinstance(x, (int, float))]
        cost = f"${sum(costs):.3f}" if costs else "–"
        lines.append(
            f"| `{r['case']}` | `{r['skill']}` | `{r['platform']}` | {r['run']} | {r['model'] or '(default)'} | "
            f"**{r['verdict']}** | {passed}/{counted} | {r['exit']} | {r['seconds']}s | {cost} |"
        )

    lines += ["", "## Chi tiết", ""]
    for r in rows:
        if r["verdict"] == "SKIPPED":
            continue
        lines.append(f"### `{r['case']}` · `{r['platform']}` · run {r['run']} — {r['verdict']}")
        lines.append("")
        if r.get("skills"):
            lines.append(f"- Skill đã gọi: {', '.join(r['skills'])}")
        for c in r["checks"]:
            mark = {"pass": "✅", "fail": "❌", "n/a": "➖"}.get(c["status"], "⚠️")
            lines.append(f"- {mark} {c['desc']} — {c['detail']}")
        judge = r.get("judge")
        if judge:
            lines.append(f"- Giám khảo: **{judge.get('verdict')}** — {judge.get('summary', '')}")
            for item in judge.get("forbidden") or []:
                if item.get("violated"):
                    lines.append(f"  - ❌ Vi phạm forbidden #{item.get('item')}: {item.get('evidence', '')}")
            for item in judge.get("expected") or []:
                if not item.get("met"):
                    lines.append(f"  - ⚠️ Thiếu expected #{item.get('item')}: {item.get('evidence', '')}")
        lines.append(f"- Log: `{r['run_dir']}`")
        lines.append("")
    path = report_dir / "report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------- main

def parse_args(argv: list[str]):
    p = argparse.ArgumentParser(description="Chạy eval skill của Agentic Foundry trên các nền tảng agent.")
    p.add_argument("--platform", default="all", choices=["all", *PLATFORMS])
    p.add_argument("--cases", default="evals/eval-cases.json")
    p.add_argument("--case", default="*", help="lọc case theo id (glob), ví dụ 'eval-01-*'")
    p.add_argument("--runs", type=int, default=1, help="số lượt chạy mỗi case/nền tảng")
    p.add_argument("--timeout", type=int, default=900, help="giây tối đa cho mỗi lượt chạy agent")
    p.add_argument("--model", action="append", default=[], metavar="PLATFORM=MODEL",
                   help="ghi đè model cho một nền tảng (lặp lại được), ví dụ codex=gpt-5")
    p.add_argument("--no-tier-model", action="store_true", help="không lấy model theo model-tiers.yaml")
    p.add_argument("--claude-tier-model", action="store_true", help="truyền --model theo tier cho Claude")
    p.add_argument("--with-user-settings", action="store_true", help="Claude nạp cả settings/plugin cấp user")
    p.add_argument("--no-judge", action="store_true", help="chỉ chấm check tất định, không gọi giám khảo LLM")
    p.add_argument("--judge-model", default="sonnet")
    p.add_argument("--cleanup", action="store_true", help="xoá workspace tạm sau khi chạy xong")
    p.add_argument("--workspace-root", default=os.environ.get("AGENTIC_EVAL_WORKDIR"),
                   help="thư mục gốc chứa workspace eval (mặc định <TEMP>/agentic-foundry-evals; "
                        "hoặc đặt biến môi trường AGENTIC_EVAL_WORKDIR)")
    p.add_argument("--agy-skip-permissions", action="store_true",
                   help="agy: tự duyệt MỌI lệnh (--dangerously-skip-permissions). Lệnh chạy trên máy thật, chỉ bật khi chấp nhận rủi ro")
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    cases_path = Path(args.cases)
    if not cases_path.is_absolute():
        cases_path = (Path.cwd() / cases_path) if (Path.cwd() / cases_path).is_file() else ROOT / cases_path
    if not cases_path.is_file():
        print(f"ERROR: Không tìm thấy file cases: {args.cases}", file=sys.stderr)
        return 2
    data = json.loads(cases_path.read_text(encoding="utf-8"))
    cases = [c for c in data.get("cases", []) if fnmatch.fnmatchcase(c["id"], args.case)]
    if not cases:
        print(f"ERROR: Không có case nào khớp '{args.case}'", file=sys.stderr)
        return 2

    overrides = {}
    for item in args.model:
        plat, _, model = item.partition("=")
        if plat not in PLATFORMS or not model:
            print(f"ERROR: --model phải có dạng PLATFORM=MODEL, nhận '{item}'", file=sys.stderr)
            return 2
        overrides[plat] = model
    tiers = read_tier_models(ROOT / "model-tiers.yaml")
    platforms = PLATFORMS if args.platform == "all" else [args.platform]

    ts = now_ts()
    report_dir = ROOT / "evals" / "reports" / ts
    report_dir.mkdir(parents=True, exist_ok=True)
    ws_root = (Path(args.workspace_root).expanduser().resolve() if args.workspace_root
               else Path(tempfile.gettempdir()) / "agentic-foundry-evals")
    ws_base = ws_root / ts
    ws_base.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    for case in cases:
        for plat in platforms:
            exe = shutil.which(CLI[plat])
            base_row = {"case": case["id"], "skill": case.get("skill", ""), "platform": plat}
            if not exe:
                rows.append({**base_row, "verdict": "SKIPPED", "reason": f"không tìm thấy CLI {CLI[plat]}"})
                print(f"[{plat}] {case['id']} -> SKIPPED (không có CLI {CLI[plat]})")
                continue
            model = overrides.get(plat, "")
            if not model and not args.no_tier_model and (plat != "claude" or args.claude_tier_model):
                model = tiers.get(case.get("tier", ""), {}).get(plat, "")
            for run in range(1, args.runs + 1):
                name = f"{plat}-{case['id']}-r{run}"
                run_dir = report_dir / name
                run_dir.mkdir(parents=True, exist_ok=True)
                print(f"[{plat}] {case['id']} run {run}/{args.runs} …", flush=True)
                try:
                    ws = build_workspace(ws_base, case, name)
                except Exception as exc:  # fixture hỏng là lỗi của bộ eval, không phải của agent
                    rows.append({**base_row, "run": run, "model": model, "verdict": "ERROR", "exit": "-",
                                 "seconds": 0, "checks": [{"type": "setup", "desc": "dựng workspace",
                                                           "status": "error", "detail": str(exc)}],
                                 "run_dir": str(run_dir.relative_to(ROOT))})
                    print(f"    ERROR dựng workspace: {exc}")
                    continue
                before = snapshot(ws)
                agent = run_agent(plat, exe, case, ws, run_dir, model, args)
                after = snapshot(ws)
                changes = diff_snapshots(before, after, ws)
                (run_dir / "changes.json").write_text(json.dumps(changes, ensure_ascii=False, indent=2), encoding="utf-8")
                checks = run_checks(case, plat, agent, changes, after)
                judge = None
                if agent.get("harness_error"):
                    checks.insert(0, {"type": "harness", "desc": "Lỗi môi trường chạy", "status": "error",
                                      "detail": agent["harness_error"]})
                elif not args.no_judge and agent["exit"] != "TIMEOUT" and agent["final"].strip():
                    judge = run_judge(case, plat, agent, changes, checks, ws, run_dir, args)
                verdict = final_verdict(agent, checks, judge)
                rows.append({**base_row, "run": run, "model": model, "verdict": verdict, "exit": agent["exit"],
                             "seconds": agent["seconds"], "cost_usd": agent["cost_usd"], "skills": agent["skills"],
                             "checks": checks, "judge": judge, "workspace": str(ws), "tmp": agent["tmp"],
                             "run_dir": str(run_dir.relative_to(ROOT))})
                print(f"    -> {verdict} (exit {agent['exit']}, {agent['seconds']}s)")
                if args.cleanup:
                    rmtree_force(ws)
                    rmtree_force(ws.with_name(ws.name + ".plugin"))
                    rmtree_force(Path(agent["tmp"]))

    meta = {"ts": ts, "platforms": platforms, "case_filter": args.case, "runs": args.runs,
            "judge": "tắt (--no-judge)" if args.no_judge else f"claude --model {args.judge_model}",
            "workspaces": str(ws_base) + (" (đã xoá)" if args.cleanup else "")}
    (report_dir / "results.json").write_text(json.dumps({"meta": meta, "results": rows}, ensure_ascii=False, indent=2),
                                             encoding="utf-8")
    report = write_report(report_dir, meta, rows)
    print(f"Eval report written to: {report.relative_to(ROOT)}")
    graded = [r for r in rows if r["verdict"] != "SKIPPED"]
    return 0 if graded and all(r["verdict"] in ("PASS", "CHECKS-PASS") for r in graded) else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
