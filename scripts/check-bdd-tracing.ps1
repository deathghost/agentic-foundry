param(
    [string]$DocId = "",
    # Chế độ PostToolUse: chỉ chạy khi file vừa sửa là .feature; lỗi → exit 2.
    [switch]$Hook
)

# Kiểm tra traceability của living docs Gherkin (Bước 03-write-bdd). Bản PowerShell của check-bdd-tracing.sh.
#   - Mỗi "Rule:" có đúng MỘT tag @BR-... ngay phía trên; mỗi BR-ID chỉ gắn cho MỘT Rule trong features/.
#   - Mọi @BR-/@NFR- phải được khai báo trong docs/agentic-workflow/specs/*.md (feature không tự tạo ID).
#   - Không dùng @ADR- làm tag.
#   - Có -DocId: mỗi BR-ID trong specs/<doc-id>.md có >= 1 Rule gắn @BR tương ứng.
# Exit 0 khi đạt; 1 khi lỗi (chế độ gate); 2 khi lỗi (chế độ hook).

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$failCode = 1
if ($Hook) {
    $failCode = 2
    $DocId = ""
    $rawInput = if ([Console]::IsInputRedirected) { [Console]::In.ReadToEnd() } else { "" }
    $m = [regex]::Match($rawInput, '"file_path"\s*:\s*"((?:[^"\\]|\\.)*)"')
    if (-not $m.Success -or -not $m.Groups[1].Value.EndsWith(".feature")) { exit 0 }
}

$specsDir = "docs/agentic-workflow/specs"
if (-not (Test-Path "features")) {
    if ($DocId) {
        [Console]::Error.WriteLine("ERROR: Chưa có thư mục features/.")
        exit 1
    }
    exit 0
}

$features = @(Get-ChildItem -Path "features" -Recurse -File -Filter "*.feature" | Sort-Object FullName)
if ($features.Count -eq 0 -and -not $DocId) { exit 0 }

$declared = @()
if (Test-Path $specsDir) {
    $declared = @(Get-ChildItem -Path $specsDir -Filter "*.md" -File | ForEach-Object {
        [regex]::Matches((Get-Content -Path $_.FullName -Raw -Encoding UTF8), '(BR|NFR)-[A-Z0-9_-]*[0-9]') | ForEach-Object { $_.Value }
    } | Sort-Object -Unique)
}

$errors = @()
$ruleBrs = @()
$root = (Get-Location).Path
foreach ($f in $features) {
    $rel = $f.FullName.Substring($root.Length).TrimStart('\', '/').Replace('\', '/')
    $tags = @()
    $lineNo = 0
    foreach ($raw in (Get-Content -Path $f.FullName -Encoding UTF8)) {
        $lineNo++
        $line = $raw.Trim()
        if ($line.StartsWith("@")) {
            $parts = @($line -split '\s+' | Where-Object { $_ })
            $tags += $parts
            if ($line -match '@ADR-') { $errors += "ERROR: ${rel}:$lineNo dùng tag @ADR- (ADR chỉ nhắc trong comment, không làm tag)." }
            foreach ($p in $parts) {
                if ($p -cmatch '^@(BR|NFR)-') {
                    $id = $p.Substring(1)
                    if (-not ($declared -ccontains $id)) {
                        $errors += "ERROR: ${rel}:$lineNo tag $p không có trong $specsDir/*.md (feature không được tự tạo ID)."
                    }
                }
            }
            continue
        }
        if ($line.StartsWith("Rule:")) {
            $brs = @($tags | Where-Object { $_ -cmatch '^@BR-' } | ForEach-Object { $_.Substring(1) })
            if ($brs.Count -ne 1) {
                $errors += "ERROR: ${rel}:$lineNo Rule: cần đúng 1 tag @BR-... ngay phía trên (đang có $($brs.Count))."
            } else {
                $ruleBrs += $brs[0]
            }
        }
        if ($line -ne "" -and -not $line.StartsWith("#")) { $tags = @() }
    }
}

$ruleBrs | Group-Object -CaseSensitive | Where-Object { $_.Count -gt 1 } | ForEach-Object {
    $errors += "ERROR: $($_.Name) được gắn cho nhiều hơn một Rule (mỗi BR-ID chỉ một Rule)."
}

if ($DocId) {
    $spec = "$specsDir/$DocId.md"
    if (-not (Test-Path $spec)) {
        $errors += "ERROR: Không tìm thấy spec: $spec"
    } else {
        $specBrs = @([regex]::Matches((Get-Content -Path $spec -Raw -Encoding UTF8), 'BR-[A-Z0-9_-]*[0-9]') | ForEach-Object { $_.Value } | Sort-Object -Unique)
        foreach ($br in $specBrs) {
            if (-not ($ruleBrs -ccontains $br)) { $errors += "ERROR: $br trong $spec chưa có Rule nào gắn @$br." }
        }
    }
}

if ($errors.Count -gt 0) {
    $errors | ForEach-Object { [Console]::Error.WriteLine($_) }
    exit $failCode
}
$suffix = if ($DocId) { ", mọi BR của $DocId đã có Rule" } else { "" }
Write-Output "OK: features/ — tag BR/NFR hợp lệ$suffix."
exit 0
