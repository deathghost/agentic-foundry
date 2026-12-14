param(
    [string]$DocId = "",
    # Chế độ PostToolUse: đọc JSON từ stdin, chỉ kiểm tra khi file vừa sửa là plans/<doc-id>.md; lỗi → exit 2.
    [switch]$Hook
)

# Kiểm tra quyền sở hữu BR/ADR trong plan (Bước 05-to-plan). Bản PowerShell của check-plan-ownership.sh.
#   - Mỗi task là heading "### Task N: ..." và có đúng một dòng "Owns: ...".
#   - Mỗi BR-ID trong specs/<doc-id>.md và mỗi ADR-ID trong tech-designs/<doc-id>.md do ĐÚNG MỘT task sở hữu.
#   - Mọi ID trên dòng Owns phải có trong spec/tech-design (không có ID treo).
# Exit 0 khi đạt; 1 khi lỗi (chế độ gate); 2 khi lỗi (chế độ hook).

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$failCode = 1
if ($Hook) {
    $failCode = 2
    $rawInput = if ([Console]::IsInputRedirected) { [Console]::In.ReadToEnd() } else { "" }
    $m = [regex]::Match($rawInput, '"file_path"\s*:\s*"((?:[^"\\]|\\.)*)"')
    if (-not $m.Success) { exit 0 }
    $file = $m.Groups[1].Value.Replace('\\', '/').Replace('\', '/')
    $pm = [regex]::Match($file, 'docs/agentic-workflow/plans/([^/]+)\.md$')
    if (-not $pm.Success) { exit 0 }
    $DocId = $pm.Groups[1].Value
}

if ([string]::IsNullOrWhiteSpace($DocId)) {
    [Console]::Error.WriteLine("Dùng: check-plan-ownership.ps1 -DocId <doc-id>")
    exit 1
}

$plan = "docs/agentic-workflow/plans/$DocId.md"
$spec = "docs/agentic-workflow/specs/$DocId.md"
$design = "docs/agentic-workflow/tech-designs/$DocId.md"

if (-not (Test-Path $plan)) {
    [Console]::Error.WriteLine("ERROR: Không tìm thấy plan: $plan")
    exit $failCode
}
if (-not (Test-Path $spec)) {
    if ($Hook) { exit 0 }
    [Console]::Error.WriteLine("ERROR: Không tìm thấy spec: $spec")
    exit 1
}

function Get-Ids([string]$Prefix, [string]$Path) {
    if (-not (Test-Path $Path)) { return @() }
    $text = Get-Content -Path $Path -Raw -Encoding UTF8
    return @([regex]::Matches($text, "$Prefix-[A-Z0-9_-]*[0-9]") | ForEach-Object { $_.Value } | Sort-Object -Unique)
}

$declared = @(@(Get-Ids "BR" $spec) + @(Get-Ids "ADR" $design) | Sort-Object -Unique)
$planLines = @(Get-Content -Path $plan -Encoding UTF8)
$ownsLines = @($planLines | Where-Object { $_ -match '^[\s*-]*(\*\*)?Owns(\*\*)?\s*:' })
$owned = @($ownsLines | ForEach-Object { [regex]::Matches($_, '(BR|ADR)-[A-Z0-9_-]*[0-9]') | ForEach-Object { $_.Value } })
$tasks = @($planLines | Where-Object { $_ -match '^### Task [0-9]+' }).Count

$errors = @()
if ($tasks -eq 0) {
    $errors += "ERROR: $plan không có heading '### Task N: ...'."
} elseif ($ownsLines.Count -ne $tasks) {
    $errors += "ERROR: $plan có $tasks task nhưng $($ownsLines.Count) dòng 'Owns:' (mỗi task cần đúng một dòng)."
}

foreach ($id in $declared) {
    $n = @($owned | Where-Object { $_ -ceq $id }).Count
    if ($n -eq 0) {
        $errors += "ERROR: $id chưa được task nào sở hữu (thêm vào dòng Owns: của task hiện thực nó)."
    } elseif ($n -gt 1) {
        $errors += "ERROR: $id bị $n task cùng sở hữu (chỉ một task được Owns)."
    }
}
foreach ($id in @($owned | Sort-Object -Unique)) {
    if (-not ($declared -ccontains $id)) {
        $errors += "ERROR: $id trên dòng Owns: không có trong spec/tech-design của $DocId (ID treo)."
    }
}

if ($errors.Count -gt 0) {
    $errors | ForEach-Object { [Console]::Error.WriteLine($_) }
    exit $failCode
}
Write-Output "OK: $plan — mọi BR/ADR do đúng một task sở hữu."
exit 0
