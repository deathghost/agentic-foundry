param(
  [string]$Iteration = "iteration-1",
  [string]$SkillName = "code-reviewer",
  [string]$Runtimes = "claude,opencode,codex,antigravity",
  [string]$Modes = "with_skill,without_skill"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$EvalDir = Join-Path $RepoRoot "evals"
$WsRoot = Join-Path $EvalDir "workspace\$Iteration"

New-Item -ItemType Directory -Force -Path $WsRoot | Out-Null

$EvalsData = Get-Content (Join-Path $EvalDir "evals.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$RuntimeList = $Runtimes.Split(",") | ForEach-Object { $_.Trim() } | Where-Object { $_ }
$ModeList = $Modes.Split(",") | ForEach-Object { $_.Trim() } | Where-Object { $_ }

foreach ($rt in $RuntimeList) {
  foreach ($mode in $ModeList) {
    foreach ($case in $EvalsData.cases) {
      $caseId = [string]$case.id
      $promptText = [string]$case.prompt
      $runDir = Join-Path $WsRoot "$rt\$mode\$caseId"
      $workDir = Join-Path $runDir "work"

      if (Test-Path $workDir) {
        Remove-Item -Recurse -Force $workDir
      }
      New-Item -ItemType Directory -Force -Path $workDir | Out-Null

      $fixturesDir = Join-Path $EvalDir "fixtures"
      if (Test-Path $fixturesDir) {
        Copy-Item -Path (Join-Path $fixturesDir "*") -Destination $workDir -Recurse -Force
      }

      if ($mode -eq "without_skill") {
        foreach ($rel in @(".claude\skills\$SkillName", ".agents\skills\$SkillName")) {
          $target = Join-Path $workDir $rel
          if (Test-Path $target) {
            Remove-Item -Recurse -Force $target
          }
        }
      }

      $stderrPath = Join-Path $runDir "stderr.log"
      switch ($rt) {
        "claude" {
          & claude -p $promptText --output-format json 1> (Join-Path $runDir "result.json") 2> $stderrPath
        }
        "opencode" {
          & opencode run $promptText --format json 1> (Join-Path $runDir "events.jsonl") 2> $stderrPath
        }
        "codex" {
          & codex exec --cd $workDir $promptText 1> (Join-Path $runDir "last_message.txt") 2> $stderrPath
        }
        "antigravity" {
          & agy run $promptText 1> (Join-Path $runDir "response.md") 2> $stderrPath
        }
        default {
          throw "Unsupported runtime: $rt"
        }
      }
    }
  }
}

$env:PYTHONPATH = $RepoRoot.Path
$env:EVAL_WORKSPACE = $WsRoot

& python -c @"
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
"@ $WsRoot $SkillName

& pytest (Join-Path $EvalDir "harness\test_skill_evals.py")
& python (Join-Path $EvalDir "harness\summarize_results.py") --workspace $WsRoot --evals (Join-Path $EvalDir "evals.json")
