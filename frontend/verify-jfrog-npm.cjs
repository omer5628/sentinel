
cat > frontend/verify-jfrog-npm.cjs <<'JS'
"use strict";

// Validate npm dependency sources before installing packages.

const fs = require("node:fs");
const path = require("node:path");

const PUBLIC_HOSTS = new Set([
  "registry.npmjs.org",
  "npmjs.org",
  "pypi.org",
  "github.com",
  "raw.githubusercontent.com",
]);

function parseUrl(value) {
  try {
    const url = new URL(value);

    if (
      url.protocol !== "https:" ||
      !url.hostname ||
      url.username ||
      url.password ||
      url.search ||
      url.hash
    ) {
      return null;
    }

    return url;
  } catch {
    return null;
  }
}

function main() {
  const registryValue = process.env.npm_config_registry || "";
  const registry = parseUrl(registryValue);

  if (
    !registry ||
    PUBLIC_HOSTS.has(registry.hostname) ||
    registry.hostname.endsWith(".npmjs.org")
  ) {
    console.error("BLOCKED: Internal JFrog npm registry required");
    process.exitCode = 2;
    return;
  }

  if (process.env.npm_config_replace_registry_host !== "always") {
    console.error("BLOCKED: npm registry redirection is disabled");
    process.exitCode = 2;
    return;
  }

  // Resolve the lockfile relative to this script, not the terminal directory.
  const lockfile = path.join(__dirname, "package-lock.json");

  if (!fs.existsSync(lockfile)) {
    console.error("BLOCKED: Frontend package-lock.json is missing");
    process.exitCode = 2;
    return;
  }

  let lock;

  try {
    lock = JSON.parse(fs.readFileSync(lockfile, "utf8"));
  } catch {
    console.error("BLOCKED: Invalid package-lock.json");
    process.exitCode = 2;
    return;
  }

  const packages = lock.packages || {};
  const issues = [];
  let checked = 0;

  for (const [name, pkg] of Object.entries(packages)) {
    if (!pkg.resolved) {
      continue;
    }

    checked++;

    const url = parseUrl(pkg.resolved);

    if (
      !url ||
      (
        url.host !== registry.host &&
        url.hostname !== "registry.npmjs.org"
      )
    ) {
      issues.push(name || "<root>");
    }
  }

  if (checked === 0) {
    issues.push("No resolved package URLs found");
  }

  if (issues.length > 0) {
    console.error("BLOCKED: Unapproved npm package sources");
    console.error(issues.slice(0, 10).join("\n"));
    console.error(`Total issues: ${issues.length}`);
    process.exitCode = 2;
    return;
  }

  console.log(
    `PASS: ${checked} npm package URLs are compatible with registry redirection`
  );

  console.log(
    "NOTE: Registry accessibility and actual network routing are not verified"
  );
}

main();
JS
