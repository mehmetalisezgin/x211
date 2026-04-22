import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, rmSync, statSync } from "node:fs";
import { resolve } from "node:path";
import process from "node:process";
import dotenv from "dotenv";

dotenv.config();

if (!process.env.OPENAI_API_KEY && process.env.OPENAI_API) {
  process.env.OPENAI_API_KEY = process.env.OPENAI_API;
}

const localPromptfoo = resolve("node_modules", ".bin", "promptfoo");
const promptfooBin = existsSync(localPromptfoo) ? localPromptfoo : "promptfoo";
const args = process.argv.slice(2);
const promptfooStateDir = resolve(".promptfoo");
const promptfooLogDir = resolve(promptfooStateDir, "logs");
const promptfooCacheDir = resolve(promptfooStateDir, "cache");

mkdirSync(promptfooLogDir, { recursive: true });
mkdirSync(promptfooCacheDir, { recursive: true });

process.env.PROMPTFOO_CONFIG_DIR ??= promptfooStateDir;
process.env.PROMPTFOO_LOG_DIR ??= promptfooLogDir;
process.env.PROMPTFOO_CACHE_PATH ??= promptfooCacheDir;
process.env.PROMPTFOO_DISABLE_TELEMETRY ??= "true";

function removeEmptyErrorLogs() {
  const errorLogPrefix = "promptfoo-error-";

  for (const entry of readdirSync(promptfooLogDir, { withFileTypes: true })) {
    if (!entry.isFile() || !entry.name.startsWith(errorLogPrefix) || !entry.name.endsWith(".log")) {
      continue;
    }

    const logPath = resolve(promptfooLogDir, entry.name);

    try {
      if (statSync(logPath).size === 0) {
        rmSync(logPath);
      }
    } catch {
      // Ignore transient file access issues during shutdown cleanup.
    }
  }
}

if (!args.length) {
  console.error("Usage: node scripts/promptfoo-runner.mjs <promptfoo-args>");
  process.exit(1);
}

const child = spawn(promptfooBin, args, {
  stdio: "inherit",
  env: process.env,
});

child.on("exit", (code, signal) => {
  removeEmptyErrorLogs();

  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code ?? 0);
});
