import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

// Script hook nằm cạnh plugin (<plugin>/.opencode/plugins/ -> <plugin>/scripts/hooks/), không phải trong
// thư mục làm việc: OpenCode chạy với cwd là dự án, nên "./scripts/hooks" chỉ đúng khi dự án chính là plugin.
// Biến AGENTIC_FOUNDRY_ROOT ghi đè khi plugin được chép đi nơi khác.
function resolveHooksDir(): string {
  const candidates = [
    process.env.AGENTIC_FOUNDRY_ROOT ? join(process.env.AGENTIC_FOUNDRY_ROOT, "scripts", "hooks") : "",
    resolve(dirname(fileURLToPath(import.meta.url)), "..", "..", "scripts", "hooks"),
    resolve(process.cwd(), "scripts", "hooks"),
  ].filter(Boolean);
  return candidates.find((dir) => existsSync(join(dir, "protect-linter-configs.sh"))) ?? candidates[candidates.length - 1];
}

const HOOKS_DIR = resolveHooksDir();

function resolvePowerShellExe(): string | null {
  for (const candidate of ["powershell.exe", "powershell", "pwsh"]) {
    try {
      execFileSync(candidate, ["-NoProfile", "-Command", "exit 0"], { stdio: "ignore" });
      return candidate;
    } catch {
      // try next candidate
    }
  }
  return null;
}

function runHookScript(baseName: string, filePath: string): void {
  if (process.platform === "win32") {
    const psExe = resolvePowerShellExe();
    if (psExe) {
      execFileSync(
        psExe,
        ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", join(HOOKS_DIR, `${baseName}.ps1`), "-TargetFile", filePath],
        { stdio: "inherit" }
      );
      return;
    }
  }
  execFileSync("bash", [join(HOOKS_DIR, `${baseName}.sh`), filePath], { stdio: "inherit" });
}

export const FoundryGatesPlugin = async () => {
  return {
    "tool.execute.before": async (input: { tool: string; args?: Record<string, unknown> }) => {
      if (input.tool === "write" || input.tool === "edit") {
        const filePath = String(input.args?.filePath ?? input.args?.path ?? "");
        if (filePath) {
          runHookScript("protect-linter-configs", filePath);
        }
      }
    },
    "tool.execute.after": async (input: { tool: string; args?: Record<string, unknown> }) => {
      if (input.tool === "write" || input.tool === "edit") {
        const filePath = String(input.args?.filePath ?? input.args?.path ?? "");
        if (filePath) {
          try {
            runHookScript("auto-lint-file", filePath);
          } catch {
            // Linter output is surfaced to agent stdout/stderr
          }
        }
      }
    },
  };
};
