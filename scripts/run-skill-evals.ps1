param(
    [ValidateSet("all", "claude", "opencode", "codex", "antigravity")]
    [string]$Platform = "all",
    [string]$CasesFile = "evals/eval-cases.json",
    # Lọc case theo id (wildcard), ví dụ: -Case "eval-01-*"
    [string]$Case = "*",
    # Số lượt chạy mỗi case/nền tảng
    [int]$Runs = 1,
    # Giây tối đa cho mỗi lượt chạy agent
    [int]$Timeout = 900,
    # Ghi đè model theo nền tảng, ví dụ: -Model "codex=gpt-5","antigravity=Gemini 4 Neon (High)"
    [string[]]$Model = @(),
    # Không lấy model theo model-tiers.yaml
    [switch]$NoTierModel,
    # Truyền --model theo tier cho Claude (mặc định Claude dùng model của phiên)
    [switch]$ClaudeTierModel,
    # Claude nạp cả settings/plugin cấp user (mặc định chỉ project + local)
    [switch]$WithUserSettings,
    # Chỉ chấm check tất định, không gọi giám khảo LLM
    [switch]$NoJudge,
    [string]$JudgeModel = "sonnet",
    # Xoá workspace tạm sau khi chạy
    [switch]$Cleanup,
    # agy: tự duyệt MỌI lệnh (--dangerously-skip-permissions). Lệnh chạy trên máy thật, chỉ bật khi chấp nhận rủi ro
    [switch]$AgySkipPermissions
)

# Lõi runner nằm ở run-skill-evals.py (dựng workspace, fixture, chấm điểm); script này chỉ chuyển tham số.
$ErrorActionPreference = "Stop"

$python = $null
foreach ($candidate in @(@("py", "-3"), @("python"), @("python3"))) {
    if (Get-Command $candidate[0] -ErrorAction SilentlyContinue) { $python = $candidate; break }
}
if (-not $python) {
    [Console]::Error.WriteLine("ERROR: Cần Python 3 (py, python hoặc python3) để chạy eval.")
    exit 2
}

$pyArgs = [System.Collections.Generic.List[string]]::new()
if ($python.Count -gt 1) { $pyArgs.AddRange([string[]]$python[1..($python.Count - 1)]) }
$pyArgs.Add((Join-Path $PSScriptRoot "run-skill-evals.py"))
$pyArgs.AddRange([string[]]@("--platform", $Platform, "--cases", $CasesFile, "--case", $Case,
        "--runs", "$Runs", "--timeout", "$Timeout", "--judge-model", $JudgeModel))
foreach ($m in $Model) { $pyArgs.AddRange([string[]]@("--model", $m)) }
if ($NoTierModel) { $pyArgs.Add("--no-tier-model") }
if ($ClaudeTierModel) { $pyArgs.Add("--claude-tier-model") }
if ($WithUserSettings) { $pyArgs.Add("--with-user-settings") }
if ($NoJudge) { $pyArgs.Add("--no-judge") }
if ($Cleanup) { $pyArgs.Add("--cleanup") }
if ($AgySkipPermissions) { $pyArgs.Add("--agy-skip-permissions") }

$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding = $utf8
$env:PYTHONIOENCODING = "utf-8"

& $python[0] @pyArgs
exit $LASTEXITCODE
