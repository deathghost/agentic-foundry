param(
    [string]$TargetFile = "",
    # Chế độ PostToolUse của Antigravity (agy): đọc {"toolCall":{"args":{"Path":...}},"cwd":...} từ stdin, chạy lint ở
    # chế độ thường, rồi luôn exit 0 và in JSON: {} khi đạt, {"overwriteResult": "..."} kèm output lint khi fail để agent thấy.
    [switch]$Agy
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

if ($Agy) {
    try {
        $rawInput = if ([Console]::IsInputRedirected) { [Console]::In.ReadToEnd() } else { "" }
        $m = [regex]::Match($rawInput, '"(Path|TargetFile|AbsolutePath|FilePath|file_path)"\s*:\s*"((?:[^"\\]|\\.)*)"')
        $c = [regex]::Match($rawInput, '"cwd"\s*:\s*"((?:[^"\\]|\\.)*)"')
        if (-not $m.Success) { Write-Output "{}"; exit 0 }
        $path = $m.Groups[2].Value.Replace('\\', '\')
        # Hook agy chạy trong thư mục chứa hooks.json; lint phải chạy tại root dự án (linters/, package.json, pom.xml).
        $root = if ($c.Success) { $c.Groups[1].Value.Replace('\\', '\') } else { Split-Path -Parent (Split-Path -Parent $PSScriptRoot) }
        Set-Location $root
        $lintOut = (cmd /c "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -TargetFile `"$path`" 2>&1") -join "`n"
        if ($LASTEXITCODE -eq 0) { Write-Output "{}"; exit 0 }
        $text = "File đã được ghi, nhưng auto-lint (scripts/hooks/auto-lint-file) báo lỗi (exit $LASTEXITCODE) cho ${path}:`n$lintOut`n" +
            "Sửa code cho hết lỗi lint; không sửa config linter để vượt qua."
        Write-Output (@{ overwriteResult = $text } | ConvertTo-Json -Compress)
    } catch {
        Write-Output "{}"
    }
    exit 0
}

if ([string]::IsNullOrWhiteSpace($TargetFile)) {
    if ([Console]::IsInputRedirected) {
        $rawInput = [Console]::In.ReadToEnd()
        if (-not [string]::IsNullOrWhiteSpace($rawInput)) {
            $m = [regex]::Match($rawInput, '"file_path"\s*:\s*"([^"]+)"')
            if ($m.Success) {
                # JSON escape đường dẫn Windows thành "\\"; đưa về một dấu "\".
                $TargetFile = $m.Groups[1].Value.Replace('\\', '\')
            }
        }
    }
}

if ([string]::IsNullOrWhiteSpace($TargetFile) -or -not (Test-Path $TargetFile -PathType Leaf)) {
    exit 0
}

# Config linter của plugin nằm trong linters/, nhưng các linter chỉ tự tìm config ở thư mục hiện tại
# hoặc thư mục cha. Nếu root dự án đã có config (chép ra theo README) thì để linter tự tìm;
# nếu chưa, truyền --config trỏ tới linters/ của dự án, rồi tới linters/ cạnh bản plugin chứa script này.
$pluginRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
function Resolve-LintConfig([string]$RootName, [string]$LintersRelPath) {
    if (Test-Path $RootName -PathType Leaf) { return $null }
    foreach ($base in @("linters", (Join-Path $pluginRoot "linters"))) {
        $candidate = Join-Path $base $LintersRelPath
        if (Test-Path $candidate -PathType Leaf) { return (Resolve-Path $candidate).Path }
    }
    return $null
}

$ext = [System.IO.Path]::GetExtension($TargetFile).ToLowerInvariant()
switch ($ext) {
    ".go" {
        if (Get-Command "golangci-lint" -ErrorAction SilentlyContinue) {
            $dir = Split-Path -Parent $TargetFile
            if ([string]::IsNullOrWhiteSpace($dir)) { $dir = "." }
            $lintArgs = @("run")
            $cfg = Resolve-LintConfig ".golangci.yml" ".golangci.yml"
            if ($cfg) { $lintArgs += @("--config", $cfg) }
            & golangci-lint @lintArgs $dir
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
    }
    { $_ -in @(".ts", ".tsx", ".jsx", ".vue") } {
        if (Test-Path "package.json") {
            $lintArgs = @("--no-install", "eslint")
            $cfg = Resolve-LintConfig "eslint.config.mjs" "eslint.config.mjs"
            if ($cfg) { $lintArgs += @("--config", $cfg) }
            & npx @lintArgs $TargetFile
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
    }
    { $_ -in @(".css", ".scss") } {
        if (Test-Path "package.json") {
            $lintArgs = @("--no-install", "stylelint")
            $cfg = Resolve-LintConfig "stylelint.config.mjs" "stylelint.config.mjs"
            if ($cfg) { $lintArgs += @("--config", $cfg) }
            & npx @lintArgs $TargetFile
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
    }
    ".sql" {
        if (Get-Command "sqlfluff" -ErrorAction SilentlyContinue) {
            $lintArgs = @("lint")
            $cfg = Resolve-LintConfig ".sqlfluff" ".sqlfluff"
            if ($cfg) { $lintArgs += @("--config", $cfg) }
            & sqlfluff @lintArgs $TargetFile
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
    }
    ".java" {
        if (Test-Path "pom.xml") {
            $lintArgs = @("-q", "checkstyle:check", "-Dcheckstyle.includeTestSourceDirectory=false")
            $cfg = Resolve-LintConfig "checkstyle.xml" "java/checkstyle.xml"
            if ($cfg) { $lintArgs += "-Dcheckstyle.configLocation=$cfg" }
            & mvn @lintArgs
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
    }
}
exit 0
