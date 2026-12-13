import { execFileSync } from "node:child_process";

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
        ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", `./scripts/hooks/${baseName}.ps1`, "-TargetFile", filePath],
        { stdio: "inherit" }
      );
      return;
    }
  }
  execFileSync(`./scripts/hooks/${baseName}.sh`, [filePath], { stdio: "inherit" });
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
