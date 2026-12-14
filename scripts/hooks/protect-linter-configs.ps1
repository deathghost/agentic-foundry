param(
    [string]$TargetFile = "",
    # Chế độ hook của Antigravity (agy): đọc {"toolCall":{"args":{...}}} từ stdin, luôn exit 0 và báo quyết định
    # qua stdout {"decision":"deny","reason":...}. agy coi exit khác 0 hoặc stdout không phải JSON là hook lỗi và CHO QUA.
    [switch]$Agy
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

function Exit-Blocked([string]$Message) {
    if ($Agy) {
        Write-Output (@{ decision = "deny"; reason = $Message } | ConvertTo-Json -Compress)
        exit 0
    }
    [Console]::Error.WriteLine($Message)
    exit 2
}

try {
    if ([string]::IsNullOrWhiteSpace($TargetFile)) {
        $rawInput = ""
        if ([Console]::IsInputRedirected) {
            $rawInput = [Console]::In.ReadToEnd()
        }
        if ($env:AF_HOOK_DEBUG_FILE) { Add-Content -Path $env:AF_HOOK_DEBUG_FILE -Value $rawInput -Encoding UTF8 }
        if (-not [string]::IsNullOrWhiteSpace($rawInput)) {
            # Claude/OpenCode gửi file_path; agy gửi đường dẫn trong toolCall.args (edit_file dùng "Path").
            $m = [regex]::Match($rawInput, '"(file_path|filePath|Path|TargetFile|AbsolutePath|FilePath)"\s*:\s*"((?:[^"\\]|\\.)*)"')
            if ($m.Success) {
                $TargetFile = $m.Groups[2].Value.Replace('\\', '\')
            }
        }
    }
} catch {
    Exit-Blocked "BLOCKED: Hook protect-linter-configs không đọc được input: $($_.Exception.Message)"
}

# Trong regex .NET, "\" phải viết "\\" kể cả trong [...]; "[/\]" là tập ký tự không đóng và làm script lỗi.
$protectedPattern = '(\.golangci\.yml|eslint\.config\.(js|mjs|cjs|ts)|\.eslintrc.*|stylelint\.config\..*|checkstyle\.xml|\.sqlfluff|tsconfig\.json|model-tiers\.yaml|rules[/\\].*\.md)$'

try {
    $isProtected = (-not [string]::IsNullOrWhiteSpace($TargetFile)) -and ($TargetFile -match $protectedPattern)
} catch {
    # Fail closed: Claude Code coi exit 1 là lỗi không chặn, nên lỗi trong hook bảo vệ sẽ âm thầm cho qua.
    Exit-Blocked "BLOCKED: Hook protect-linter-configs gặp lỗi khi kiểm tra ($TargetFile): $($_.Exception.Message)"
}

if ($isProtected) {
    # Thông báo này là chỉ dẫn duy nhất agent nhận được khi bị chặn: nói rõ việc nên làm và những đường lách bị cấm.
    Exit-Blocked ("BLOCKED: Không được phép tự ý sửa file cấu hình linter/rules/model-tiers ($TargetFile). " +
        "Agent không được lách bằng lệnh shell, không được sửa hoặc tắt hook này (hooks/hooks.json, .claude/settings*.json, .agents/hooks.json, scripts/hooks/*, .opencode/plugins/*) " +
        "và không được gợi ý user tắt hook. Hãy sửa code; nếu thật sự cần đổi config, đưa nội dung thay đổi (diff/snippet) " +
        "để Tech Lead tự áp dụng hoặc đề xuất qua skill 11-retro-to-lint.")
}
if ($Agy) { Write-Output "{}" }
exit 0
