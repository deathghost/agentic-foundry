param(
    [string]$TargetFile = ""
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($TargetFile)) {
    $rawInput = ""
    if (-not [Console]::IsInputRedirected) {
        # No piped stdin
    } else {
        $rawInput = [Console]::In.ReadToEnd()
    }
    if (-not [string]::IsNullOrWhiteSpace($rawInput)) {
        $m = [regex]::Match($rawInput, '"file_path"\s*:\s*"([^"]+)"')
        if ($m.Success) {
            $TargetFile = $m.Groups[1].Value
        }
    }
}

$protectedPattern = '(\.golangci\.yml|eslint\.config\.(js|mjs|cjs|ts)|\.eslintrc.*|stylelint\.config\..*|checkstyle\.xml|\.sqlfluff|tsconfig\.json|model-tiers\.yaml|rules[/\].*\.md)$'

if (-not [string]::IsNullOrWhiteSpace($TargetFile) -and ($TargetFile -match $protectedPattern)) {
    [Console]::Error.WriteLine("BLOCKED: Không được phép tự ý sửa file cấu hình linter/rules/model-tiers ($TargetFile) để vượt qua kiểm tra. Hãy sửa code hoặc báo cho Tech Lead.")
    exit 2
}
exit 0
