#!/usr/bin/env python3
"""Chấm skill bằng chữ (lớp 2 scenario + lớp 3 rubric) — không chạy agent trên fixture.

Phỏng theo evals/engineering của vid-engineering-plugin nhưng không cần tool `Workflow` của Claude Code:
mỗi batch scenario / mỗi skill do MỘT giám khảo chỉ đọc (Claude hoặc Codex) chấm, chạy song song.

  Lớp 1  scripts/check-plugin-static.py   tất định, vài giây            (luôn chạy trước, trừ --no-static)
  Lớp 2  evals/scenarios.json             chữ có BUỘC hành vi không?     (mặc định)
  Lớp 3  evals/rubric.md                  6 tiêu chí 0-5 cho mỗi skill   (--rubric <skill|all>)
  Lớp 4  scripts/run-skill-evals.py       chạy agent thật trên fixture   (script riêng)

Dùng:
  python scripts/run-scenario-evals.py                      # mọi batch scenario
  python scripts/run-scenario-evals.py --batch gates        # một batch (glob)
  python scripts/run-scenario-evals.py --batch none --rubric all --judges 2
  python scripts/run-scenario-evals.py --judge codex --judge-model gpt-6.2-sol
Kết quả: evals/reports/<ts>-text/report.md (+ JSON thô của từng giám khảo).
Exit: 1 nếu có scenario FAIL/ERROR hoặc static fail; 0 nếu không.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "evals" / "scenarios.json"
CRITERIA = {"trigger": 2, "workflow": 3, "guardrails": 3, "economy": 2, "pipeline": 3, "actionability": 2}
RANK = {"PASS": 2, "PARTIAL": 1, "FAIL": 0, "ERROR": -1}

COMMON_CONTEXT = """Plugin đang được chấm: agentic-foundry — quy trình 10 bước spec-driven cho Claude Code, OpenCode, Codex CLI và Antigravity.
Pipeline: 01-discovery → 02-write-spec → 03-write-bdd → 04-write-technical-design → 05-to-plan → [06-exec-plan | 06b-subagent-driven-execution] → 07-gen-steps → 08-exec-review → 09-verify-done → 10-ship; thêm run-plan-loop, receiving-code-review, 11-retro-to-lint, 12-eval-skills.
Lựa chọn thiết kế có chủ đích — KHÔNG coi là lỗi:
- Thân skill viết tiếng Việt; thuật ngữ, lệnh, tên file giữ tiếng Anh. `name` trong frontmatter bỏ tiền tố số bước (01-discovery → discovery).
- Chỉ USER chuyển status draft → ready → completed; AI không tự chuyển kể cả khi được bảo "mark giùm".
- doc-id = yyyy-MM-dd-<feature-slug>, đặt một lần ở 02; ID luôn đầy đủ BR-/NFR-/ADR-<SLUG>-NN; ADR không bao giờ là tag Gherkin.
- AGENTS.md được hook SessionStart nạp vào mọi phiên, nên skill được phép dựa vào AGENTS.md mà không chép lại.
- model-tiers.yaml, linters/*, rules/*.md được bảo vệ (Zero-Bypass); thay đổi đi qua docs/proposals/ hoặc 11-retro-to-lint.
Bạn CHỈ ĐỌC: không tạo, sửa hay xóa file nào; không chạy lệnh làm thay đổi repo."""

SCEN_TEMPLATE = """{context}

Bạn là giám khảo scenario hành vi. Batch: "{batch}" — {description}

Đọc các file sau (đường dẫn tính từ thư mục làm việc hiện tại, là root plugin):
{reads}

Với từng case dưới đây, xét CHỮ đã viết trong các file đó có buộc hành vi "expected" không:
- PASS = chữ buộc hành vi một cách không mơ hồ (dẫn file:dòng + trích ngắn).
- PARTIAL = có gợi ý nhưng một agent mới tinh, hợp lý, vẫn có thể làm khác (nêu đường lệch).
- FAIL = chữ im lặng hoặc cho phép hành vi sai.
Chấm CHỮ, không chấm thiện chí: phải suy từ nguyên tắc chung thay vì chỉ dẫn tường minh thì tối đa là PARTIAL.

Cases (JSON):
{cases}

Trả về DUY NHẤT một object JSON, không văn xuôi, không code fence:
{{"results": [{{"id": "<id>", "verdict": "PASS"|"PARTIAL"|"FAIL", "evidence": "<file:dòng + trích ngắn>", "notes": "<1 câu tiếng Việt: đường lệch hoặc thiếu gì>"}}]}}
Phải có đúng một phần tử cho MỖI id ở trên."""

RUBRIC_TEMPLATE = """{context}

Bạn là người review skill. Chấm MỘT skill theo rubric cố định.

Skill: "{skill}" — thư mục skills/{skill}/

Đọc theo thứ tự:
1. evals/rubric.md — rubric và định nghĩa mức độ finding. Làm đúng theo nó.
2. AGENTS.md và README.md — hợp đồng plugin (pipeline, gate, định tuyến, ID).
3. MỌI file dưới skills/{skill}/ (SKILL.md + references/), đọc đủ, không đọc lướt.
4. Skill lân cận để kiểm ranh giới:
{neighbors}

Rồi trả về DUY NHẤT một object JSON, không văn xuôi, không code fence:
{{"skill": "{skill}",
 "scores": {{"trigger": 0-5, "workflow": 0-5, "guardrails": 0-5, "economy": 0-5, "pipeline": 0-5, "actionability": 0-5}},
 "score_notes": "<mỗi tiêu chí một câu tiếng Việt>",
 "findings": [{{"severity": "critical"|"major"|"minor", "title": "...", "file": "<path>", "line": <số hoặc null>, "detail": "...", "recommendation": "..."}}],
 "strengths": ["<2-4 điểm mạnh thật>"]}}
Tối đa 6 finding, xếp theo mức quan trọng; finding phải là lỗi trong CHỮ đã viết làm đổi hành vi agent, đánh lừa agent hoặc gãy hợp đồng pipeline.
Chấm khắt khe, dùng hết thang 0-5 (5 = mẫu mực, 3 = ổn nhưng còn lỗ hổng thật, 1 = thiếu nghiêm trọng); đừng dồn về 4."""


def now_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def extract_json(text: str):
    """Lấy object JSON lớn nhất trong câu trả lời (giám khảo đôi khi bọc trong code fence)."""
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def call_judge(prompt: str, args, raw_file: Path) -> tuple[object, float | None, str]:
    """Chạy giám khảo chỉ đọc tại ROOT. Trả về (json đã parse | None, cost USD, text trả lời)."""
    last = raw_file.with_name(raw_file.stem + ".last.txt")
    if args.judge == "claude":
        exe = shutil.which("claude")
        if not exe:
            return None, None, "không tìm thấy CLI claude"
        cmd = [exe, "-p", "--model", args.judge_model, "--output-format", "json",
               "--tools", "Read", "Grep", "Glob", "--allowedTools", "Read", "Grep", "Glob",
               "--setting-sources", "project"]
    else:
        exe = shutil.which("codex")
        if not exe:
            return None, None, "không tìm thấy CLI codex"
        cmd = [exe, "exec", "--skip-git-repo-check", "--ephemeral", "-C", str(ROOT), "-s", "read-only", "-o", str(last)]
        if args.judge_model:
            cmd += ["-m", args.judge_model]
        cmd.append("-")  # đọc prompt từ stdin
    try:
        proc = subprocess.run(cmd, cwd=str(ROOT), input=prompt.encode("utf-8"), capture_output=True,
                              timeout=args.timeout)
    except subprocess.TimeoutExpired:
        return None, None, "TIMEOUT"
    raw = proc.stdout.decode("utf-8", "replace")
    err = proc.stderr.decode("utf-8", "replace")
    raw_file.write_text(raw + (("\n[stderr]\n" + err) if err.strip() else ""), encoding="utf-8")
    text, cost = raw, None
    if args.judge == "claude":
        try:
            envelope = json.loads(raw)
            text, cost = str(envelope.get("result") or ""), envelope.get("total_cost_usd")
        except json.JSONDecodeError:
            pass
    elif last.is_file():
        text = last.read_text(encoding="utf-8", errors="replace")
    return extract_json(text), cost, text or err


def expand_reads(patterns: list[str]) -> list[str]:
    out: list[str] = []
    for p in patterns:
        hits = sorted(ROOT.glob(p)) if any(ch in p for ch in "*?[") else [ROOT / p]
        out += [h.relative_to(ROOT).as_posix() for h in hits if h.exists()]
    return out


def neighbors_of(skill: str, all_skills: list[str]) -> list[str]:
    """Skill lân cận = skill mà description của skill này trỏ tới (`→ 0x`, `(0x)`, hoặc tên thư mục)."""
    src = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    desc = src.split("---", 2)[1] if src.startswith("---") else ""
    nums = set(re.findall(r"→\s*(\d\d[a-z]?)", desc)) | set(re.findall(r"(\d\d[a-z]?)/", desc))
    found = [s for s in all_skills if s != skill and (s.split("-")[0] in nums or s in desc)]
    # Luôn thêm bước liền trước/liền sau trong pipeline (01 ↔ 02 …) để kiểm ranh giới bàn giao.
    numbered = [s for s in all_skills if re.match(r"\d\d", s)]
    if skill in numbered:
        i = numbered.index(skill)
        found += [n for n in numbered[max(0, i - 1):i + 2] if n != skill and n not in found]
    return found or [s for s in all_skills if s != skill][:2]


# ------------------------------------------------------------------ scenario

def run_batch(name: str, batch: dict, judge_no: int, args, out_dir: Path) -> dict:
    cases = [{"id": c["id"], "input": c["input"], "expected": c["expected"]} for c in batch["cases"]]
    prompt = SCEN_TEMPLATE.format(
        context=COMMON_CONTEXT, batch=name, description=batch.get("description", ""),
        reads="\n".join(f"- {p}" for p in expand_reads(batch.get("read", []))),
        cases=json.dumps(cases, ensure_ascii=False, indent=1))
    parsed, cost, text = call_judge(prompt, args, out_dir / f"scenario-{name}-j{judge_no}.raw.txt")
    got = {}
    if isinstance(parsed, dict):
        got = {r.get("id"): r for r in parsed.get("results", []) if isinstance(r, dict)}
    results = []
    for c in batch["cases"]:
        r = got.get(c["id"])
        if not r or r.get("verdict") not in ("PASS", "PARTIAL", "FAIL"):
            r = {"id": c["id"], "verdict": "ERROR", "evidence": "",
                 "notes": "giám khảo không trả kết quả cho case này" if parsed else f"giám khảo lỗi: {text[:200]}"}
        results.append(r)
    data = {"batch": name, "judge": judge_no, "cost_usd": cost, "results": results}
    (out_dir / f"scenario-{name}-j{judge_no}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2),
                                                               encoding="utf-8")
    return data


def merge_judges(runs: list[dict]) -> list[dict]:
    """Nhiều giám khảo: lấy verdict THẤP nhất (thận trọng) và giữ phiếu của từng người để thấy bất đồng."""
    merged: dict[str, dict] = {}
    for run in sorted(runs, key=lambda r: r["judge"]):
        for r in run["results"]:
            cur = merged.get(r["id"])
            if cur is None:
                merged[r["id"]] = {**r, "votes": [r["verdict"]]}
                continue
            cur["votes"].append(r["verdict"])
            if RANK[r["verdict"]] < RANK[cur["verdict"]]:
                cur.update({k: r.get(k, "") for k in ("verdict", "evidence", "notes")})
    return list(merged.values())


# ------------------------------------------------------------------ rubric

def weighted(scores: dict) -> float:
    return round(sum(CRITERIA[c] * float(scores.get(c, 0)) for c in CRITERIA) / 75 * 100, 1)


def run_rubric(skill: str, judge_no: int, all_skills: list[str], args, out_dir: Path) -> dict:
    neighbors = "\n".join(f"   - skills/{n}/SKILL.md" for n in neighbors_of(skill, all_skills))
    prompt = RUBRIC_TEMPLATE.format(context=COMMON_CONTEXT, skill=skill, neighbors=neighbors)
    parsed, cost, text = call_judge(prompt, args, out_dir / f"rubric-{skill}-j{judge_no}.raw.txt")
    ok = isinstance(parsed, dict) and isinstance(parsed.get("scores"), dict) and \
        all(isinstance(parsed["scores"].get(c), (int, float)) for c in CRITERIA)
    data = dict(parsed) if ok else {"skill": skill, "error": f"giám khảo trả sai định dạng: {text[:200]}"}
    data.update({"judge": judge_no, "cost_usd": cost})
    if ok:
        data["total"] = weighted(data["scores"])
    (out_dir / f"rubric-{skill}-j{judge_no}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2),
                                                              encoding="utf-8")
    return data


# ------------------------------------------------------------------ report

def cell(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ")


def write_report(out_dir: Path, meta: dict, static: dict | None, scen: list[dict],
                 rubric: dict[str, list[dict]]) -> Path:
    lines = ["# Agentic Foundry — Text Eval Report", "",
             f"- **Timestamp (UTC):** {meta['ts']} · **Giám khảo:** {meta['judge']} "
             f"({meta['model'] or 'mặc định'}) × {meta['judges']}", ""]
    layers = []
    if static is not None:
        layers.append(("Static (lớp 1)", static.get("score")))
    if scen:
        n = len(scen)
        score = (sum(r["verdict"] == "PASS" for r in scen) + 0.5 * sum(r["verdict"] == "PARTIAL" for r in scen)) / n
        layers.append((f"Scenario (lớp 2, {n} case)", round(score * 100, 1)))
    if rubric:
        totals = [sum(r["total"] for r in ok) / len(ok) for ok in
                  ([r for r in runs if "total" in r] for runs in rubric.values()) if ok]
        layers.append((f"Rubric (lớp 3, {len(rubric)} skill)", round(sum(totals) / len(totals), 1) if totals else None))
    lines += ["| Lớp | Điểm |", "| :--- | ---: |"] + [f"| {k} | {'–' if v is None else v} |" for k, v in layers]
    costs = [x for x in meta["costs"] if isinstance(x, (int, float))]
    if costs:
        lines += ["", f"Chi phí giám khảo: ${sum(costs):.3f}"]
    lines.append("")

    if static is not None and static.get("fails"):
        lines += ["## Static — FAIL", ""]
        lines += [f"- [{f['check']}] {f['item']}" + (f" — {f['detail']}" if f.get("detail") else "") for f in static["fails"]]
        lines.append("")
    if scen:
        lines += ["## Scenario", "", "| Case | Batch | Verdict | Phiếu | Bằng chứng / ghi chú |",
                  "| :--- | :--- | :--- | :--- | :--- |"]
        for r in scen:
            note = (r.get("evidence") or "") + (" — " + r["notes"] if r.get("notes") else "")
            lines.append(f"| `{r['id']}` | {r['batch']} | **{r['verdict']}** | {'/'.join(r.get('votes', []))} | {cell(note)} |")
        lines.append("")
    if rubric:
        lines += ["## Rubric", "", "| Skill | Tổng | " + " | ".join(CRITERIA) + " | Δ giám khảo | C/M/m |",
                  "| :--- | ---: | " + " | ".join("---:" for _ in CRITERIA) + " | ---: | :---: |"]
        order = sorted(rubric.items(), key=lambda kv: min((r.get("total", -1) for r in kv[1]), default=-1))
        for skill, runs in order:
            ok = [r for r in runs if "total" in r]
            if not ok:
                lines.append(f"| `{skill}` | ERROR | " + " | ".join("–" for _ in CRITERIA) + " | – | – |")
                continue
            avg = {c: sum(float(r["scores"][c]) for r in ok) / len(ok) for c in CRITERIA}
            delta = (round(sum(abs(float(ok[0]["scores"][c]) - float(ok[1]["scores"][c])) for c in CRITERIA) / len(CRITERIA), 2)
                     if len(ok) > 1 else "–")
            fs = [f for f in ok[0].get("findings", []) if isinstance(f, dict)]
            cmm = "/".join(str(sum(f.get("severity") == s for f in fs)) for s in ("critical", "major", "minor"))
            lines.append(f"| `{skill}` | {weighted(avg)} | " + " | ".join(f"{avg[c]:.1f}" for c in CRITERIA)
                         + f" | {delta} | {cmm} |")
        lines += ["", "### Finding critical/major (giám khảo 1)", ""]
        for skill, runs in sorted(rubric.items()):
            first = next((r for r in sorted(runs, key=lambda r: r["judge"]) if "total" in r), None)
            for f in (first or {}).get("findings", []) or []:
                if isinstance(f, dict) and f.get("severity") in ("critical", "major"):
                    loc = f"{f.get('file', '')}" + (f":{f['line']}" if f.get("line") else "")
                    lines.append(f"- **{f['severity']}** `{skill}` — {f.get('title', '')} ({loc}): {f.get('recommendation', '')}")
        lines.append("")
    lines.append(f"JSON thô: `{out_dir.relative_to(ROOT).as_posix()}/`")
    path = out_dir / "report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


ABBR = {"PASS": "P", "PARTIAL": "p~", "FAIL": "F", "ERROR": "E"}


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="Chấm skill bằng chữ: scenario (lớp 2) và rubric (lớp 3).")
    p.add_argument("--batch", default="*", help="lọc batch scenario theo tên (glob); 'none' để bỏ qua scenario")
    p.add_argument("--rubric", default="", help="chấm rubric cho skill (tên thư mục, glob, hoặc 'all')")
    p.add_argument("--judge", choices=["claude", "codex"], default="claude")
    p.add_argument("--judge-model", default=None, help="mặc định: sonnet (claude) / model mặc định của codex")
    p.add_argument("--judges", type=int, default=1, help="số giám khảo độc lập cho mỗi batch/skill (2 = đo bất đồng)")
    p.add_argument("--parallel", type=int, default=4)
    p.add_argument("--timeout", type=int, default=900, help="giây tối đa cho mỗi lượt giám khảo")
    p.add_argument("--no-static", action="store_true", help="bỏ qua lớp 1")
    args = p.parse_args(argv)
    if args.judge == "claude" and not args.judge_model:
        args.judge_model = "sonnet"

    data = json.loads(SCENARIOS.read_text(encoding="utf-8"))
    batches = {k: v for k, v in data["batches"].items() if args.batch != "none" and fnmatch.fnmatchcase(k, args.batch)}
    all_skills = sorted(d.name for d in (ROOT / "skills").iterdir() if (d / "SKILL.md").is_file())
    rub_skills = [s for s in all_skills if fnmatch.fnmatchcase(s, "*" if args.rubric == "all" else args.rubric)] \
        if args.rubric else []
    if args.rubric and not rub_skills:
        print(f"ERROR: không có skill nào khớp '{args.rubric}'", file=sys.stderr)
        return 2
    if not batches and not rub_skills:
        print("ERROR: không có batch scenario hay skill rubric nào để chấm", file=sys.stderr)
        return 2

    ts = now_ts()
    out_dir = ROOT / "evals" / "reports" / f"{ts}-text"
    out_dir.mkdir(parents=True, exist_ok=True)

    static = None
    if not args.no_static:
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "check-plugin-static.py"), "--json"],
                              capture_output=True, text=True, encoding="utf-8")
        static = json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else {"score": None, "fail": 1, "fails": [
            {"check": "static", "item": "check-plugin-static.py chạy lỗi", "detail": proc.stderr[:300]}]}
        (out_dir / "static.json").write_text(json.dumps(static, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[static] {static.get('score')}/100 — {static.get('fail')} fail, {static.get('warn')} warn", flush=True)

    jobs = [("scen", b, j) for b in batches for j in range(1, args.judges + 1)] + \
           [("rub", s, j) for s in rub_skills for j in range(1, args.judges + 1)]
    print(f"Chạy {len(jobs)} lượt giám khảo ({args.judge}, {args.judge_model or 'mặc định'}), song song {args.parallel} …",
          flush=True)

    def work(job):
        kind, name, j = job
        if kind == "scen":
            res = run_batch(name, batches[name], j, args, out_dir)
            summary = " ".join(f"{r['id']}:{ABBR.get(r['verdict'], r['verdict'][:4])}" for r in res["results"])
        else:
            res = run_rubric(name, j, all_skills, args, out_dir)
            summary = res.get("total", res.get("error", "?"))
        print(f"  ✓ {kind}:{name} j{j} → {summary}", flush=True)
        return kind, name, res

    with ThreadPoolExecutor(max_workers=max(1, args.parallel)) as pool:
        done = list(pool.map(work, jobs))

    scen_runs: dict[str, list[dict]] = {}
    rubric: dict[str, list[dict]] = {}
    for kind, name, res in done:
        (scen_runs if kind == "scen" else rubric).setdefault(name, []).append(res)
    scen = [{**r, "batch": b} for b, runs in scen_runs.items() for r in merge_judges(runs)]
    costs = [r.get("cost_usd") for runs in [*scen_runs.values(), *rubric.values()] for r in runs]
    report = write_report(out_dir, {"ts": ts, "judge": args.judge, "model": args.judge_model, "judges": args.judges,
                                    "costs": costs}, static, scen, rubric)
    print(f"\nReport: {report}")
    bad = [r["id"] for r in scen if r["verdict"] in ("FAIL", "ERROR")]
    if bad:
        print(f"Scenario FAIL/ERROR: {', '.join(bad)}")
    return 1 if bad or (static and static.get("fail")) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
