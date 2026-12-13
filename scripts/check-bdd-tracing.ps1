$ErrorActionPreference = "Stop"

if (-not (Test-Path "features") -or -not (Test-Path "docs/agentic-workflow/specs")) {
    exit 0
}

$matches = Select-String -Path "features/*" -Pattern "@ADR-" -Recurse -ErrorAction SilentlyContinue
if ($matches) {
    [Console]::Error.WriteLine("ERROR: Không được dùng tag @ADR- trong file .feature (chỉ dùng @BR- và @story-).")
    exit 1
}
exit 0
