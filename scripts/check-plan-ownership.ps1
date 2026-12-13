$ErrorActionPreference = "Stop"

if (-not (Test-Path "docs/agentic-workflow/plans")) {
    exit 0
}

Get-ChildItem -Path "docs/agentic-workflow/plans" -Filter "*.md" -File | ForEach-Object {
    $content = Get-Content -Path $_.FullName -Raw
    if ($content -match "(?m)^### Task " -and $content -notmatch "(?m)Owns:") {
        [Console]::Error.WriteLine("WARN: Plan $($_.FullName) có Task nhưng chưa khai báo dòng 'Owns: BR-..., ADR-...'.")
    }
}
exit 0
