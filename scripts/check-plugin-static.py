#!/usr/bin/env python3
"""Check tất định (không gọi LLM) cho chính plugin agentic-foundry.

Lớp 1 của bộ eval (xem skills/12-eval-skills/SKILL.md): rẻ, chạy vài giây, nên chạy
trước mọi lần sửa skill và trong CI. Bắt các lỗi cấu trúc mà LLM judge hay bỏ sót:
frontmatter sai, tham chiếu tới file không tồn tại, hook trỏ sai script, skill mới
chưa có trong bảng định tuyến hoặc chưa có eval nào (drift coverage).

Dùng:  python scripts/check-plugin-static.py [--json]
Exit:  0 khi không có check `fail`; 1 khi có (check `warn` không tính điểm, không làm fail).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS: list[dict] = []

# Skill không cần eval hành vi riêng, kèm lý do (hiện trong báo cáo).
EVAL_EXEMPT = {
    "12-eval-skills": "skill đánh giá chính bộ eval; được kiểm gián tiếp mỗi lần chạy eval",
}
# Script kiểm tra phải có đủ cặp .sh/.ps1 cùng tham số (AGENTS.md §7).
PAIRED_SCRIPT_GLOBS = ("check-*.sh", "trace-coverage.sh", "resolve-base-sha.sh", "hooks/*.sh")
PAIR_EXEMPT = {"hooks/run-hook.sh", "hooks/session-start.sh"}  # chỉ Claude Code gọi, luôn qua bash
VALID_ARTIFACT_SUBDIRS = {"specs", "tech-designs", "plans", "discovery"}
DESC_MAX = 1024
SKILL_MAX_LINES = 500


def add(check: str, item: str, ok: bool, detail: str = "", warn: bool = False) -> None:
    RESULTS.append({"check": check, "item": item,
                    "status": "pass" if ok else ("warn" if warn else "fail"), "detail": detail})


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def frontmatter(src: str) -> dict | None:
    """YAML tối giản: `key: value` cấp 1 và giá trị gập nhiều dòng (`>-`, `|`)."""
    m = re.match(r"^---\r?\n(.*?)\r?\n---", src, re.S)
    if not m:
        return None
    fm: dict[str, str] = {}
    key = None
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if kv:
            key = kv.group(1)
            fm[key] = re.sub(r"^[>|][-+]?\s*$", "", kv.group(2)).strip().strip('"\'')
        elif key and re.match(r"^\s+\S", line):
            fm[key] = (fm[key] + " " if fm[key] else "") + line.strip()
    return fm


# ------------------------------------------------------------------ inventory
skill_dirs = sorted(d.name for d in (ROOT / "skills").iterdir() if (d / "SKILL.md").is_file())
# Quy ước: `name` trong frontmatter = tên thư mục bỏ tiền tố số bước ("01-discovery" → "discovery").
skill_name_of = {d: re.sub(r"^\d\d[a-z]?-", "", d) for d in skill_dirs}
known_skill_refs = set(skill_dirs) | set(skill_name_of.values())
agents_md = read(ROOT / "AGENTS.md")

# ------------------------------------------------------------------ C1 manifest
try:
    pj = json.loads(read(ROOT / ".claude-plugin" / "plugin.json"))
    for k in ("name", "version", "description", "author"):
        add("C1-manifest", f"plugin.json có {k}", bool(pj.get(k)))
except Exception as exc:  # noqa: BLE001 - báo cáo mọi lỗi parse
    add("C1-manifest", "plugin.json parse được", False, str(exc))

# ------------------------------------------------------------------ C2 hooks
try:
    hooks = json.loads(read(ROOT / "hooks" / "hooks.json"))
    add("C2-hooks", "hooks/hooks.json parse được", True)
    blob = json.dumps(hooks)
    scripts = set(re.findall(r"scripts/hooks/([\w.-]+\.sh)", blob))
    add("C2-hooks", "hooks.json gọi ít nhất một script", bool(scripts))
    for s in sorted(scripts):
        add("C2-hooks", f"script hook tồn tại: scripts/hooks/{s}", (ROOT / "scripts" / "hooks" / s).is_file())
    dispatcher = read(ROOT / "scripts" / "hooks" / "run-hook.sh")
    case_block = dispatcher.split('case "$name" in', 1)[-1].split("esac", 1)[0]
    allowed = set(re.findall(r"^\s*([\w|-]+)\)", case_block, re.M))
    allowed = {n for group in allowed for n in group.split("|")}
    for name in sorted(set(re.findall(r'run-hook\.sh\\?"? ([\w-]+)', blob))):
        add("C2-hooks", f"run-hook.sh nhận tên hook '{name}'", name in allowed)
        base = (ROOT / "scripts" / "hooks" / name) if name in ("protect-linter-configs", "auto-lint-file") \
            else (ROOT / "scripts" / name)
        add("C2-hooks", f"hook '{name}' có bản .sh và .ps1",
            base.with_suffix(".sh").is_file() and base.with_suffix(".ps1").is_file())
    events = hooks.get("hooks", {})
    guard = any("protect-linter-configs" in json.dumps(g) and re.search(r"Edit|Write", g.get("matcher", ""))
                for g in events.get("PreToolUse", []))
    add("C2-hooks", "PreToolUse(Edit|Write) gọi protect-linter-configs (Zero-Bypass)", guard)
    add("C2-hooks", "SessionStart gọi session-start.sh (nạp AGENTS.md + PLUGIN_ROOT)",
        any("session-start.sh" in json.dumps(g) for g in events.get("SessionStart", [])))
except Exception as exc:  # noqa: BLE001
    add("C2-hooks", "hooks/hooks.json parse được", False, str(exc))
for extra in (".agents/hooks.json", ".gemini/settings.json"):
    p = ROOT / extra
    if p.is_file():
        try:
            data = json.loads(read(p))
            add("C2-hooks", f"{extra} parse được", True)
            for ref in sorted(set(re.findall(r"scripts/hooks/([\w.-]+\.(?:sh|ps1))", json.dumps(data)))):
                add("C2-hooks", f"{extra}: script tồn tại scripts/hooks/{ref}",
                    (ROOT / "scripts" / "hooks" / ref).is_file())
        except json.JSONDecodeError as exc:
            add("C2-hooks", f"{extra} parse được", False, str(exc))
oc_cfg = ROOT / ".opencode" / "opencode.json"
if oc_cfg.is_file():
    cfg = json.loads(read(oc_cfg))
    for p in cfg.get("plugin", []):
        add("C2-hooks", f"opencode.json: plugin tồn tại {p}", (ROOT / p).is_file() or (ROOT / ".opencode" / p).is_file())
    for p in cfg.get("instructions", []):
        add("C2-hooks", f"opencode.json: instructions tồn tại {p}", (ROOT / p).is_file())

# ------------------------------------------------------------------ C3 commands
cmd_sets: dict[str, set[str]] = {}
for cmd_dir in ("commands", ".opencode/commands"):
    d = ROOT / cmd_dir
    cmd_sets[cmd_dir] = {f.name for f in d.glob("*.md")} if d.is_dir() else set()
    for f in sorted(d.glob("*.md")) if d.is_dir() else []:
        src = read(f)
        fm = frontmatter(src) or {}
        add("C3-commands", f"{cmd_dir}/{f.name}: có description", bool(fm.get("description")))
        add("C3-commands", f"{cmd_dir}/{f.name}: có argument-hint", bool(fm.get("argument-hint")), warn=True)
        add("C3-commands", f"{cmd_dir}/{f.name}: truyền $ARGUMENTS", "$ARGUMENTS" in src)
        named = set(re.findall(r"skills/([\w-]+)/SKILL\.md", src)) | set(re.findall(r"skill `([\w-]+)`", src))
        add("C3-commands", f"{cmd_dir}/{f.name}: trỏ tới skill có thật", bool(named) and named <= known_skill_refs,
            ", ".join(sorted(named)) or "không thấy skill nào được nhắc")
a, b = cmd_sets["commands"], cmd_sets[".opencode/commands"]
add("C3-commands", "commands/ và .opencode/commands/ có cùng danh sách lệnh", a == b,
    f"chỉ Claude: {sorted(a - b)}; chỉ OpenCode: {sorted(b - a)}")

# ------------------------------------------------------------------ C4-C6 skills
for d in skill_dirs:
    path = ROOT / "skills" / d / "SKILL.md"
    src = read(path)
    fm = frontmatter(src)
    add("C4-frontmatter", f"{d}: có frontmatter", fm is not None)
    if fm:
        add("C4-frontmatter", f"{d}: name khớp tên thư mục (bỏ tiền tố số bước)", fm.get("name") == skill_name_of[d],
            f"name={fm.get('name')}, cần {skill_name_of[d]}")
        desc = fm.get("description", "")
        add("C4-frontmatter", f"{d}: description không rỗng", bool(desc))
        add("C4-frontmatter", f"{d}: description <= {DESC_MAX} ký tự", len(desc) <= DESC_MAX, f"{len(desc)} ký tự")
        add("C4-frontmatter", f"{d}: description có tín hiệu 'Dùng khi'/'Trigger'",
            bool(re.search(r"dùng khi|trigger|use when", desc, re.I)))
        add("C4-frontmatter", f"{d}: description có 'KHÔNG dùng khi' (ranh giới với skill lân cận)",
            bool(re.search(r"không dùng khi|do not use|not for", desc, re.I)), warn=True)
    lines = src.count("\n") + 1
    add("C5-size", f"{d}: SKILL.md <= {SKILL_MAX_LINES} dòng", lines <= SKILL_MAX_LINES, f"{lines} dòng")

    skill_root = ROOT / "skills" / d
    texts = {path: src, **{p: read(p) for p in skill_root.rglob("*.md") if p != path}}
    for owner, text in texts.items():
        for ref in sorted(set(re.findall(r"(?<![\w/.-])((?:skills/[\w-]+/)?references/[\w.-]+\.md)", text))):
            target = ROOT / ref if ref.startswith("skills/") else skill_root / ref
            add("C6-references", f"{rel(owner)}: {ref} tồn tại", target.is_file())
        for ref in sorted(set(re.findall(r"(?<![\w/.-])(skills/[\w-]+)/SKILL\.md", text))):
            add("C6-references", f"{rel(owner)}: {ref}/SKILL.md tồn tại", (ROOT / ref / "SKILL.md").is_file())
        for ref in sorted(set(re.findall(r"(?<![\w/.-])(scripts/[\w./-]+\.(?:sh|ps1|py))", text))):
            add("C6-references", f"{rel(owner)}: {ref} tồn tại", (ROOT / ref).is_file())
    ref_dir = skill_root / "references"
    if ref_dir.is_dir():
        mentioned = "\n".join(texts.values())
        for rf in sorted(ref_dir.glob("*.md")):
            add("C6-references", f"{d}: references/{rf.name} được nhắc tới", rf.name in mentioned, warn=True)

# ------------------------------------------------------------------ C7 định tuyến
routing = agents_md.split("## 2.", 1)[-1].split("\n## 3.", 1)[0]
for d in skill_dirs:
    add("C7-routing", f"{d}: có dòng trong bảng định tuyến AGENTS.md §2", f"`{d}`" in routing)
for named in sorted(set(re.findall(r"`(\d\d[a-z]?-[\w-]+|receiving-code-review|run-plan-loop)`", routing))):
    add("C7-routing", f"AGENTS.md §2 trỏ tới skill có thật: {named}", named in skill_dirs)
tiers_src = read(ROOT / "model-tiers.yaml")
routed = set(re.findall(r"^  ([\w-]+):\s*$", tiers_src.split("step_routing:", 1)[-1], re.M))
for d in skill_dirs:
    # model-tiers.yaml được bảo vệ (Zero-Bypass) nên thiếu chỉ là cảnh báo; đề xuất qua docs/proposals/.
    add("C7-routing", f"{d}: có mục trong model-tiers.yaml step_routing", d in routed, warn=True)

# ------------------------------------------------------------------ C8 đường dẫn artifact & ID
doc_files = [ROOT / "AGENTS.md", ROOT / "README.md", *(ROOT / "skills").rglob("*.md"),
             *(ROOT / "agents").glob("*.md"), *(ROOT / "commands").glob("*.md")]
bad_paths: list[str] = []
abbrev: list[str] = []
for f in doc_files:
    text = read(f)
    for sub in set(re.findall(r"docs/agentic-workflow/([a-z-]+)/", text)) - VALID_ARTIFACT_SUBDIRS:
        bad_paths.append(f"{rel(f)} → {sub}")
    for n, line in enumerate(text.splitlines(), 1):
        # ID viết tắt (BR-01, ADR-02) bị cấm; bỏ qua dòng đang nói về chính lệnh cấm đó.
        if re.search(r"\b(BR|NFR|ADR)-\d", line) and not re.search(r"viết tắt|❌|KHÔNG|không|never|sai|cấm", line, re.I):
            abbrev.append(f"{rel(f)}:{n}")
add("C8-paths", "mọi docs/agentic-workflow/<x>/ dùng thư mục hợp lệ", not bad_paths, "; ".join(bad_paths))
add("C8-ids", "không có ID viết tắt (BR-01, ADR-01) ngoài câu cấm", not abbrev, "; ".join(abbrev[:10]))
for d in ("02-write-spec", "04-write-technical-design", "05-to-plan"):
    src = read(ROOT / "skills" / d / "SKILL.md")
    add("C9-lifecycle", f"{d}: nhắc draft và ready", "draft" in src and "ready" in src)
    add("C9-lifecycle", f"{d}: nói rõ chỉ user được chuyển ready",
        bool(re.search(r"(chỉ|only)\s+(user|người dùng)", src, re.I)))

# ------------------------------------------------------------------ C10 script
for pattern in PAIRED_SCRIPT_GLOBS:
    for sh in sorted((ROOT / "scripts").glob(pattern)):
        key = sh.relative_to(ROOT / "scripts").as_posix()
        if key not in PAIR_EXEMPT:
            add("C10-scripts", f"scripts/{key} có bản .ps1", sh.with_suffix(".ps1").is_file())
bash = shutil.which("bash")
for sh in sorted((ROOT / "scripts").rglob("*.sh")):
    if bash:
        r = subprocess.run([bash, "-n", str(sh)], capture_output=True, text=True)
        add("C10-scripts", f"{rel(sh)}: bash -n", r.returncode == 0, r.stderr.strip()[:200])
for py in sorted((ROOT / "scripts").glob("*.py")):
    try:
        compile(read(py), str(py), "exec")
        add("C10-scripts", f"{rel(py)}: compile", True)
    except SyntaxError as exc:
        add("C10-scripts", f"{rel(py)}: compile", False, str(exc))

# ------------------------------------------------------------------ C11 bộ eval & coverage
covered: dict[str, list[str]] = {d: [] for d in skill_dirs}
try:
    cases = json.loads(read(ROOT / "evals" / "eval-cases.json"))["cases"]
    add("C11-evals", "evals/eval-cases.json parse được", True)
    ids = [c["id"] for c in cases]
    add("C11-evals", "id case không trùng", len(ids) == len(set(ids)))
    for c in cases:
        add("C11-evals", f"{c['id']}: skill có thật ({c.get('skill')})", c.get("skill") in skill_dirs)
        if c.get("skill") in covered:
            covered[c["skill"]].append(c["id"])
        fx = c.get("fixture") or {}
        overlays = fx.get("overlay") or []
        for p in [fx.get("dir"), *([overlays] if isinstance(overlays, str) else overlays), fx.get("gitdir_overlay"), fx.get("state_overlay")]:
            if p:
                add("C11-evals", f"{c['id']}: fixture tồn tại {p}", (ROOT / p).is_dir())
        for chk in c.get("checks", []):
            if "pattern" in chk:
                try:
                    re.compile(chk["pattern"])
                except re.error as exc:
                    add("C11-evals", f"{c['id']}: regex hợp lệ ({chk.get('desc')})", False, str(exc))
except Exception as exc:  # noqa: BLE001
    add("C11-evals", "evals/eval-cases.json parse được", False, str(exc))
try:
    scen = json.loads(read(ROOT / "evals" / "scenarios.json"))
    add("C11-evals", "evals/scenarios.json parse được", True)
    sids: list[str] = []
    for bname, batch in scen.get("batches", {}).items():
        for p in batch.get("read", []):
            found = any(ROOT.glob(p)) if any(ch in p for ch in "*?[") else (ROOT / p).exists()
            add("C11-evals", f"scenarios/{bname}: đường dẫn read tồn tại {p}", found)
        for case in batch.get("cases", []):
            sids.append(case["id"])
            for s in case.get("skills", []):
                add("C11-evals", f"scenarios/{case['id']}: skill có thật ({s})", s in skill_dirs)
                if s in covered:
                    covered[s].append(case["id"])
    add("C11-evals", "id scenario không trùng", len(sids) == len(set(sids)))
except FileNotFoundError:
    add("C11-evals", "evals/scenarios.json tồn tại", False)
except Exception as exc:  # noqa: BLE001
    add("C11-evals", "evals/scenarios.json parse được", False, str(exc))
for d in skill_dirs:
    if d in EVAL_EXEMPT:
        add("C11-coverage", f"{d}: miễn eval", True, EVAL_EXEMPT[d])
    else:
        add("C11-coverage", f"{d}: có ít nhất một eval case hoặc scenario", bool(covered[d]),
            ", ".join(covered[d]) or "chưa có case nào — thêm vào evals/eval-cases.json hoặc evals/scenarios.json")

# ------------------------------------------------------------------ C12 agents
skill_text = agents_md + "".join(read(p) for p in (ROOT / "skills").rglob("*.md"))
for f in sorted((ROOT / "agents").glob("*.md")):
    fm = frontmatter(read(f)) or {}
    add("C12-agents", f"agents/{f.name}: name khớp tên file", fm.get("name") == f.stem, f"name={fm.get('name')}")
    add("C12-agents", f"agents/{f.name}: có description", bool(fm.get("description")))
    add("C12-agents", f"agents/{f.name}: được AGENTS.md hoặc một skill nhắc tới", f.stem in skill_text, warn=True)

# ------------------------------------------------------------------ điểm
scored = [r for r in RESULTS if r["status"] != "warn"]
passed = sum(1 for r in scored if r["status"] == "pass")
score = round(passed / len(scored) * 100, 1) if scored else 0.0
fails = [r for r in RESULTS if r["status"] == "fail"]
warns = [r for r in RESULTS if r["status"] == "warn"]

if "--json" in sys.argv:
    print(json.dumps({"score": score, "total": len(scored), "pass": passed, "fail": len(fails), "warn": len(warns),
                      "fails": fails, "warns": warns}, ensure_ascii=False, indent=2))
else:
    print(f"STATIC SCORE: {score}/100  ({passed}/{len(scored)} pass, {len(fails)} fail, {len(warns)} warn)")
    if fails:
        print("\nFAIL:")
        for r in fails:
            print(f"  ✗ [{r['check']}] {r['item']}" + (f" — {r['detail']}" if r["detail"] else ""))
    if warns:
        print("\nCẢNH BÁO (không tính điểm):")
        for r in warns:
            print(f"  ⚠ [{r['check']}] {r['item']}" + (f" — {r['detail']}" if r["detail"] else ""))
sys.exit(1 if fails else 0)
