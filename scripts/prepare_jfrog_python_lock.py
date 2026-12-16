#!/usr/bin/env python3
"""Prepare and verify a shared Python lockfile using an internal JFrog index."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tomllib
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "uv.lock"
ENV_FILE = ROOT / ".env"


def load_env(path: Path) -> dict[str, str]:
    """Read configuration without executing shell commands."""
    result = {}

    if not path.is_file():
        return result

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        result[key.strip()] = value.strip().strip("\"'")

    return result


def versions(lock: dict) -> Counter:
    """Preserve package versions, including platform-specific duplicates."""
    return Counter(
        (package["name"], package["version"])
        for package in lock.get("package", [])
    )


def audit_sources(lock: dict, index: str) -> list[str]:
    """Reject sources outside the approved JFrog registry origin."""
    expected = urlsplit(index)
    problems = []
    count = 0

    for package in lock.get("package", []):
        name = package.get("name", "unknown")
        source = package.get("source", {})

        urls = []

        if "registry" in source:
            count += 1
            urls.append(source["registry"])
        elif not any(k in source for k in ("editable", "directory", "virtual")):
            problems.append(f"{name}: unsupported source type")

        for artifact in [package.get("sdist"), *package.get("wheels", [])]:
            if isinstance(artifact, dict) and artifact.get("url"):
                urls.append(artifact["url"])

        for url in urls:
            parsed = urlsplit(url)

            if (
                parsed.scheme != "https"
                or parsed.hostname != expected.hostname
                or parsed.port != expected.port
                or parsed.username
                or parsed.password
            ):
                problems.append(f"{name}: non-JFrog dependency source")
                break

    if count == 0:
        problems.append("No registry dependencies found")

    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prepare",
        action="store_true",
        help="Regenerate uv.lock through the configured private index",
    )
    args = parser.parse_args()

    if not LOCK.is_file():
        print("FAIL: uv.lock does not exist")
        return 1

    settings = load_env(ENV_FILE)
    index = settings.get("JFROG_PYPI_INDEX_URL", "")
    parsed = urlsplit(index)

    if not args.prepare:
        print("READINESS CHECK")
        print(f"Lockfile: {LOCK.name}")
        print(
            "JFrog PyPI:",
            "CONFIGURED" if index else "MISSING",
        )
        print("No files changed")
        return 0

    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or not any(
            item in parsed.hostname.lower()
            for item in ("jfrog", "artifactory")
        )
    ):
        print("FAIL: Configure a credential-free internal JFrog PyPI HTTPS URL")
        return 2

    original = LOCK.read_bytes()
    old_lock = tomllib.loads(original.decode("utf-8"))
    old_versions = versions(old_lock)

    env = os.environ.copy()

    for key in (
        "UV_INDEX",
        "UV_INDEX_URL",
        "UV_EXTRA_INDEX_URL",
        "UV_DEFAULT_INDEX",
        "UV_CONFIG_FILE",
        "PIP_INDEX_URL",
        "PIP_EXTRA_INDEX_URL",
    ):
        env.pop(key, None)

    env["UV_PYTHON_DOWNLOADS"] = "0"

    command = [
        "uv",
        "lock",
        "--refresh",
        "--no-config",
        "--no-python-downloads",
        "--default-index",
        index,
    ]

    accepted = False

    try:
        print("Refreshing lockfile against internal JFrog PyPI...")

        result = subprocess.run(
            command,
            cwd=ROOT,
            env=env,
            check=False,
        )

        if result.returncode:
            print("FAIL: uv lock failed")
            return result.returncode

        with LOCK.open("rb") as stream:
            new_lock = tomllib.load(stream)

        new_versions = versions(new_lock)

        if new_versions != old_versions:
            print("FAIL: Dependency versions changed")

            removed = old_versions - new_versions
            added = new_versions - old_versions

            for (name, version), count in sorted(removed.items()):
                print(f"  OLD: {name}=={version} ({count})")

            for (name, version), count in sorted(added.items()):
                print(f"  NEW: {name}=={version} ({count})")

            return 2

        problems = audit_sources(new_lock, index)

        if problems:
            print("FAIL: Dependency source audit")

            for problem in problems[:20]:
                print(" ", problem)

            if len(problems) > 20:
                print(f"  Additional problems: {len(problems) - 20}")

            return 2

        accepted = True

        print("PASS: All package versions preserved")
        print("PASS: Registry and artifact URLs use JFrog")
        print("PASS: Shared uv.lock prepared")
        print("NOTE: Package downloads and Docker builds are not yet verified")
        return 0

    except FileNotFoundError:
        print("FAIL: uv is not installed")
        return 2
    except (OSError, ValueError, tomllib.TOMLDecodeError) as exc:
        print(f"FAIL: Lock preparation error: {type(exc).__name__}")
        return 2
    finally:
        if not accepted:
            LOCK.write_bytes(original)
            print("RESTORED: Original uv.lock")


if __name__ == "__main__":
    sys.exit(main())
