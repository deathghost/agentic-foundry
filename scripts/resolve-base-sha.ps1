$ErrorActionPreference = "Stop"

foreach ($ref in @("main", "master", "origin/main", "origin/master")) {
    git rev-parse --verify --quiet $ref 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        git merge-base $ref HEAD
        exit 0
    }
}

$roots = git rev-list --max-parents=0 HEAD
if ($roots) {
    ($roots -split "`r?`n") | Select-Object -Last 1
}
