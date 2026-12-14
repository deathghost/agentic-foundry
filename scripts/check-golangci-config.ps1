# Kiểm tra config golangci-lint của dự án Go có thực sự áp dụng được rule của plugin không.
# Các lỗi dưới đây đều không làm `golangci-lint run` báo lỗi: rule chỉ âm thầm mất tác dụng.
#   1. Còn module path giả của config mẫu (README §3: "Dự án Go: thay module path").
#   2. pkg của depguard dùng biến khác $gostd (vd. $all): depguard chỉ hiểu $gostd trong pkg, nên rule không khớp gói nào.
#   3. Khóa v1 linters-settings trong config v2: golangci-lint v2 bỏ qua cả khối.
#   4. golangci-lint config verify báo lỗi schema (chỉ chạy khi đã cài golangci-lint).
# Exit 0 khi đạt hoặc không phải dự án Go, 1 khi có lỗi.

$ErrorActionPreference = "Stop"
# Thông báo tiếng Việt đọc đúng khi agent/CI bắt output (PowerShell 5.1 mặc định ghi theo bảng mã OEM).
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

$placeholder = "example.com/your-module"

if (-not (Test-Path "go.mod" -PathType Leaf)) {
    Write-Output "OK: Không có go.mod ở thư mục hiện tại - bỏ qua kiểm tra config golangci-lint"
    exit 0
}

# Cùng thứ tự tìm config với scripts/hooks/auto-lint-file: root dự án trước, rồi linters/.
$config = $null
foreach ($candidate in @(".golangci.yml", ".golangci.yaml", "linters/.golangci.yml")) {
    if (Test-Path $candidate -PathType Leaf) { $config = $candidate; break }
}
if (-not $config) {
    [Console]::Error.WriteLine("WARN: Dự án Go nhưng không thấy .golangci.yml ở root hay trong linters/ - bỏ qua")
    exit 0
}

$script:errors = $false
function Write-ConfigError([string]$Message, [object[]]$Details = @()) {
    [Console]::Error.WriteLine("ERROR: ${config}: $Message")
    foreach ($d in $Details) { [Console]::Error.WriteLine("    $d") }
    $script:errors = $true
}

$lines = @(Get-Content -Path $config -Encoding UTF8)
function Find-ConfigLines([string]$Pattern) {
    $found = @()
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match $Pattern) { $found += "$($i + 1):$($lines[$i])" }
    }
    return , $found
}

$hits = Find-ConfigLines ([regex]::Escape($placeholder))
if ($hits.Count -gt 0) {
    $mod = $null
    try { $mod = (& go list -m 2>$null | Select-Object -First 1) } catch { $mod = $null }
    $modHint = ""
    if ($mod) { $modHint = " ($mod)" }
    Write-ConfigError "còn module path giả '$placeholder' (rule depguard không khớp gói nào). Thay bằng module path trong go.mod$modHint theo README §3:" $hits
}

$hits = Find-ConfigLines 'pkg:\s*["'']?\$(?!gostd(["''\s]|$))'
if ($hits.Count -gt 0) {
    Write-ConfigError 'pkg của depguard dùng biến không được hỗ trợ (chỉ có $gostd; $all/$test chỉ dùng cho files):' $hits
}

if (((Find-ConfigLines '^version:\s*["'']?2').Count -gt 0) -and ((Find-ConfigLines '^linters-settings:').Count -gt 0)) {
    Write-ConfigError "config version 2 nhưng dùng khóa v1 'linters-settings:' - golangci-lint v2 bỏ qua cả khối; chuyển thành 'linters.settings:'"
}

if (Get-Command "golangci-lint" -ErrorAction SilentlyContinue) {
    # Chạy qua cmd để gộp stderr mà không bị PowerShell 5.1 bọc thành NativeCommandError.
    $verify = @(cmd /c "golangci-lint config verify --config `"$config`" 2>&1")
    if ($LASTEXITCODE -ne 0) {
        Write-ConfigError "golangci-lint config verify báo lỗi:" $verify
    }
} else {
    [Console]::Error.WriteLine("WARN: Chưa cài golangci-lint - bỏ qua 'golangci-lint config verify'")
}

if ($script:errors) { exit 1 }
Write-Output "OK: $config hợp lệ và không còn module path giả"
exit 0
