#!/usr/bin/env python3
"""Validate Python lockfile sources for an internal JFrog build."""

from __future__ import annotations

import os
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_HOSTS = {
    "pypi.org",
    "files.pythonhosted.org",
    "test.pypi.org",
}


def read_index() -> str:
    """Read the configured PyPI index without executing the env file."""
    for key in ("UV_DEFAULT_INDEX", "JFROG_PYPI_INDEX_URL"):
        value = os.environ.get(key, "").strip()
        if value:
            return value

    path = ROOT / ".env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("JFROG_PYPI_INDEX_URL="):
                return line.split("=", 1)[1].strip().strip("\"'")

    return ""


def get_origin(url: str) -> tuple[str, int] | None:
    """Extract a credential-free HTTPS origin."""
    try:
        parsed = urlsplit(url)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            return None

        return parsed.hostname.lower(), parsed.port or 443
    except ValueError:
        return None


def main() -> int:
    index = read_index()
    expected = get_origin(index)

    if not expected or expected[0] in PUBLIC_HOSTS:
        print("BLOCKED: Valid private JFrog PyPI index required")
        return 2

    lockfile = ROOT / "uv.lock"
    if not lockfile.is_file():
        print("BLOCKED: uv.lock is missing")
        return 2

    try:
        with lockfile.open("rb") as stream:
            lock = tomllib.load(stream)
    except (OSError, tomllib.TOMLDecodeError):
        print("BLOCKED: Invalid uv.lock")
        return 2

    problems = []
    registry_count = 0

    for package in lock.get("package", []):
        name = package.get("name", "unknown")
        source = package.get("source", {})
        urls = []

        if "registry" in source:
            registry_count += 1
            urls.append(source["registry"])
        elif not any(
            key in source
            for key in ("editable", "directory", "virtual")
        ):
            problems.append(f"{name}: unsupported source")
            continue

        sdist = package.get("sdist")
        if isinstance(sdist, dict) and sdist.get("url"):
            urls.append(sdist["url"])

        for wheel in package.get("wheels", []):
            if isinstance(wheel, dict) and wheel.get("url"):
                urls.append(wheel["url"])

        if any(get_origin(url) != expected for url in urls):
            problems.append(f"{name}: unapproved dependency URL")

    if registry_count == 0:
        problems.append("No registry packages found")

    if problems:
        print("BLOCKED: Lockfile source validation failed")
        for problem in problems[:10]:
            print(" -", problem)
        print(f"Total issues: {len(problems)}")
        return 2

    print(f"PASS: {registry_count} registry packages use JFrog")
    print("NOTE: Network access and package availability not verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
