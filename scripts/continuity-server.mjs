import { randomUUID } from "node:crypto";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { hostname } from "node:os";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const repositoryRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const stateRoot = resolve(repositoryRoot, ".dcvm-state");
const processInstance = randomUUID();
const processStartedAt = new Date().toISOString();
const port = Number.parseInt(process.env.PORT ?? "3000", 10);

function readOptional(path, fallback = null) {
  try {
    return readFileSync(path, "utf8").trim();
  } catch (error) {
    if (error?.code === "ENOENT") return fallback;
    throw error;
  }
}

function gitRevision() {
  try {
    return execFileSync("git", ["rev-parse", "HEAD"], {
      cwd: repositoryRoot,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
  } catch {
    return null;
  }
}

function state() {
  return {
    format: "dcvm-smoke-state/1",
    processInstance,
    processStartedAt,
    processUptimeSeconds: Number(process.uptime().toFixed(3)),
    observedAt: new Date().toISOString(),
    pid: process.pid,
    hostname: hostname(),
    kernelBootId: readOptional("/proc/sys/kernel/random/boot_id"),
    gitRevision: gitRevision(),
    templateSeed: readOptional(resolve(stateRoot, "template-seed")),
    sessionStartCount: Number.parseInt(
      readOptional(resolve(stateRoot, "session-start-count"), "0"),
      10,
    ),
    lastSessionStart: readOptional(resolve(stateRoot, "last-session-start")),
    durableMarker: readOptional(resolve(stateRoot, "durable-marker")),
  };
}

const server = createServer((request, response) => {
  if (request.method === "GET" && request.url === "/health") {
    response.writeHead(200, { "content-type": "text/plain; charset=utf-8" });
    response.end("ok\n");
    return;
  }
  if (request.method === "GET" && request.url === "/state") {
    response.writeHead(200, { "content-type": "application/json" });
    response.end(`${JSON.stringify(state(), null, 2)}\n`);
    return;
  }
  response.writeHead(404, { "content-type": "text/plain; charset=utf-8" });
  response.end("not found\n");
});

server.listen(port, "0.0.0.0", () => {
  console.log(
    `DCVM_SMOKE_SERVER_READY port=${port} instance=${processInstance}`,
  );
});

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => {
    server.close(() => process.exit(0));
  });
}
