param(
    [Parameter(Mandatory = $true)]
    [string]$DocId
)

# Kiểm tra traceability cho <doc-id>:
#   - Mỗi BR-ID trong specs/<doc-id>.md có >= 1 trace trong code sản phẩm (PROD) và >= 1 trong test (TEST).
#   - Mỗi ADR-ID trong tech-designs/<doc-id>.md có >= 1 trace trong code sản phẩm (PROD).
# Exit 0 khi đủ trace, 1 khi thiếu trace hoặc thiếu spec.

$ErrorActionPreference = "Stop"
# Thông báo tiếng Việt đọc đúng khi agent/CI bắt output (PowerShell 5.1 mặc định ghi theo bảng mã OEM).
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$specFile = Join-Path "docs/agentic-workflow/specs" "$DocId.md"
if (-not (Test-Path $specFile)) {
    [Console]::Error.WriteLine("ERROR: Không tìm thấy spec file: $specFile")
    exit 1
}

$specContent = Get-Content -Path $specFile -Raw -Encoding UTF8
$brMatches = [regex]::Matches($specContent, "BR-[A-Z0-9_-]*[0-9]")
$brIds = @($brMatches | ForEach-Object { $_.Value } | Sort-Object -Unique)

# BR-ID và ADR-ID phải kết thúc bằng chữ số để không bắt nhầm chữ "ADR-ID" trong văn bản.
# KHÔNG ghi ADR-ID/BR-ID cụ thể trong comment của script: script nằm trong repo nên sẽ bị đếm như một trace giả.
$designFile = Join-Path "docs/agentic-workflow/tech-designs" "$DocId.md"
$adrIds = @()
if (Test-Path $designFile) {
    $designContent = Get-Content -Path $designFile -Raw -Encoding UTF8
    $adrMatches = [regex]::Matches($designContent, "ADR-[A-Z0-9_-]*[0-9]")
    $adrIds = @($adrMatches | ForEach-Object { $_.Value } | Sort-Object -Unique)
} else {
    [Console]::Error.WriteLine("WARN: Không tìm thấy tech-design: $designFile - bỏ qua kiểm tra ADR-ID")
}

if ($brIds.Count -eq 0 -and $adrIds.Count -eq 0) {
    Write-Output "OK: Không có BR-ID/ADR-ID nào cần trace cho $DocId"
    exit 0
}

$testInclude = @("*_test.go", "*.spec.*", "*.test.*", "*Test.java", "*.feature")
# .agentic/ chứa sổ và báo cáo của workflow (gói diff, review có ghi BR/ADR-ID): đếm chúng là trace thì gate xanh giả.
$prodExcludeDirs = @("docs", ".git", ".agentic", "node_modules", "vendor", "target", "build", "dist", "agentic-foundry")
$prodExcludeFiles = @("*_test.go", "*.spec.*", "*.test.*", "*Test.java")

# So thư mục loại trừ trên đường dẫn TƯƠNG ĐỐI so với thư mục hiện tại: nếu dùng đường dẫn tuyệt đối,
# repo nằm dưới một thư mục tên "build"/"dist"/"agentic-foundry"... sẽ bị loại toàn bộ file.
$rootFull = (Get-Location).Path.TrimEnd('\', '/')
$allFiles = @(Get-ChildItem -Path "." -Recurse -File -ErrorAction SilentlyContinue | Where-Object {
        $rel = $_.FullName.Substring($rootFull.Length).Replace('\', '/')
        $excludedDir = $false
        foreach ($d in $prodExcludeDirs) {
            if ($rel -match "/$([regex]::Escape($d))(/|$)") { $excludedDir = $true; break }
        }
        -not $excludedDir
    })

$prodFiles = @($allFiles | Where-Object {
        $name = $_.Name
        $isTestFile = $false
        foreach ($pat in $prodExcludeFiles) {
            if ($name -like $pat) { $isTestFile = $true; break }
        }
        -not $isTestFile
    })
$testFiles = @($allFiles | Where-Object {
        $name = $_.Name
        $isTest = $false
        foreach ($pat in $testInclude) {
            if ($name -like $pat) { $isTest = $true; break }
        }
        $isTest
    })

$missing = $false
foreach ($br in $brIds) {
    $prodHits = ($prodFiles | Where-Object {
        Select-String -Path $_.FullName -SimpleMatch $br -Quiet -ErrorAction SilentlyContinue
    } | Measure-Object).Count

    $testHits = ($testFiles | Where-Object {
        Select-String -Path $_.FullName -SimpleMatch $br -Quiet -ErrorAction SilentlyContinue
    } | Measure-Object).Count

    if ($prodHits -lt 1 -or $testHits -lt 1) {
        [Console]::Error.WriteLine("CRITICAL GAP: $br thiếu trace (PROD=$prodHits, TEST=$testHits)")
        $missing = $true
    }
}

foreach ($adr in $adrIds) {
    # Khớp có ranh giới: một ADR-ID không được khớp vào ID dài hơn có cùng tiền tố (vd. số 1 trong số 10).
    $adrPattern = [regex]::Escape($adr) + "(?![A-Za-z0-9_-])"
    $prodHits = ($prodFiles | Where-Object {
        Select-String -Path $_.FullName -Pattern $adrPattern -CaseSensitive -Quiet -ErrorAction SilentlyContinue
    } | Measure-Object).Count

    if ($prodHits -lt 1) {
        [Console]::Error.WriteLine("CRITICAL GAP: $adr thiếu code trace (PROD=$prodHits)")
        $missing = $true
    }
}

if ($missing) {
    exit 1
}
exit 0
