import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const planflow = join(scriptDir, "planflow.py");
const candidates = process.platform === "win32"
  ? [["py", ["-3"]], ["python", []], ["python3", []]]
  : [["python3", []], ["python", []]];

let lastError;
for (const [command, prefixArgs] of candidates) {
  const result = spawnSync(command, [...prefixArgs, planflow, ...process.argv.slice(2)], {
    stdio: "inherit",
  });
  if (result.error) {
    if (result.error.code === "ENOENT") {
      lastError = result.error;
      continue;
    }
    throw result.error;
  }
  process.exit(result.status ?? 0);
}

console.error("error: could not find Python. Tried: " + candidates.map(([command]) => command).join(", "));
if (lastError?.message) {
  console.error(lastError.message);
}
process.exit(127);
