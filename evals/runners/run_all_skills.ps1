param(
  [string]$Iteration = "iteration-1",
  [string]$Runtimes = "claude,opencode,codex,antigravity",
  [string]$Modes = "with_skill,without_skill",
  [string]$SkillsFilter = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$EvalDir = Join-Path $RepoRoot "evals"
$SkillsRoot = Join-Path $EvalDir "skills"
$BatchWs = Join-Path $EvalDir "workspace\$Iteration"

if (-not (Test-Path $SkillsRoot)) {
  throw "Không tìm thấy thư mục: $SkillsRoot"
}

New-Item -ItemType Directory -Force -Path $BatchWs | Out-Null

$RuntimeList = $Runtimes.Split(",") | ForEach-Object { $_.Trim() } | Where-Object { $_ }
$ModeList = $Modes.Split(",") | ForEach-Object { $_.Trim() } | Where-Object { $_ }
$AllowedSkills = @($SkillsFilter.Split(",") | ForEach-Object { $_.Trim() } | Where-Object { $_ })

$SkillDirs = @(
  Get-ChildItem -Path $SkillsRoot -Directory | Sort-Object Name | Where-Object {
    $hasEvals = Test-Path (Join-Path $_.FullName "evals.json")
    $matchesFilter = ($AllowedSkills.Count -eq 0) -or ($AllowedSkills -contains $_.Name)
    $hasEvals -and $matchesFilter
  }
)

if ($SkillDirs.Count -eq 0) {
  throw "Không có skill hợp lệ nào trong $SkillsRoot"
}

$AllRows = @()

foreach ($skillDir in $SkillDirs) {
  $skillName = $skillDir.Name
  $evalsFile = Join-Path $skillDir.FullName "evals.json"
  $gtFile = Join-Path $skillDir.FullName "ground-truth.json"
  $fixturesDir = Join-Path $skillDir.FullName "fixtures"
  $skillWs = Join-Path $BatchWs $skillName

  New-Item -ItemType Directory -Force -Path $skillWs | Out-Null
  $evalsData = Get-Content $evalsFile -Raw -Encoding UTF8 | ConvertFrom-Json

  Write-Host "`n=== [$skillName] Chạy $($evalsData.cases.Count) case trên $Runtimes ($Modes) ==="

  foreach ($rt in $RuntimeList) {
    foreach ($mode in $ModeList) {
      foreach ($case in $evalsData.cases) {
        $caseId = [string]$case.id
        $promptText = [string]$case.prompt
        $runDir = Join-Path $skillWs "$rt\$mode\$caseId"
        $workDir = Join-Path $runDir "work"

        if (Test-Path $workDir) {
          Remove-Item -Recurse -Force $workDir
        }
        New-Item -ItemType Directory -Force -Path $workDir | Out-Null

        if (Test-Path $fixturesDir) {
          Copy-Item -Path (Join-Path $fixturesDir "*") -Destination $workDir -Recurse -Force
        }

        if ($mode -eq "without_skill") {
          foreach ($rel in @(".claude\skills\$skillName", ".agents\skills\$skillName")) {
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
  $env:EVAL_WORKSPACE = $skillWs
  $env:EVAL_EVALS_FILE = $evalsFile
  if (Test-Path $gtFile) {
    $env:EVAL_GROUND_TRUTH_FILE = $gtFile
  }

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
"@ $skillWs $skillName

  & pytest (Join-Path $EvalDir "harness\test_skill_evals.py")
  & python (Join-Path $EvalDir "harness\summarize_results.py") --workspace $skillWs --evals $evalsFile --out-dir $skillWs

  $skillSummaryPath = Join-Path $skillWs "summary.json"
  if (Test-Path $skillSummaryPath) {
    $sObj = Get-Content $skillSummaryPath -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($r in $sObj.rows) {
      $enriched = [ordered]@{ skill = $skillName }
      foreach ($prop in $r.PSObject.Properties) {
        $enriched[$prop.Name] = $prop.Value
      }
      $AllRows += [PSCustomObject]$enriched
    }
  }
}

$allJsonPath = Join-Path $BatchWs "all-skills-summary.json"
$allCsvPath = Join-Path $BatchWs "all-skills-comparison.csv"
@{ rows = $AllRows } | ConvertTo-Json -Depth 6 | Out-File -FilePath $allJsonPath -Encoding UTF8

if ($AllRows.Count -gt 0) {
  $AllRows | Export-Csv -Path $allCsvPath -NoTypeInformation -Encoding UTF8
}

Write-Host "`nHoàn tất eval toàn bộ skill. Báo cáo gộp lưu tại:"
Write-Host "- $allJsonPath"
Write-Host "- $allCsvPath"
