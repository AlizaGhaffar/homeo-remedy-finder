// Starts the FastAPI backend for e2e tests on a fresh SQLite DB seeded with SAMPLE data.
import { spawn, spawnSync } from "node:child_process";
import { rmSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const backendDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../backend");
const python = path.join(
  backendDir,
  ".venv",
  process.platform === "win32" ? "Scripts/python.exe" : "bin/python",
);
const env = { ...process.env, DATABASE_URL: "sqlite:///./e2e.db" };

rmSync(path.join(backendDir, "e2e.db"), { force: true });
for (const args of [
  ["-m", "alembic", "upgrade", "head"],
  ["-m", "app.importers", "load-sample"],
]) {
  const res = spawnSync(python, args, { cwd: backendDir, env, stdio: "inherit" });
  if (res.status !== 0) process.exit(res.status ?? 1);
}

const server = spawn(python, ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8100"], {
  cwd: backendDir,
  env,
  stdio: "inherit",
});
for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => server.kill(signal));
server.on("exit", (code) => process.exit(code ?? 0));
