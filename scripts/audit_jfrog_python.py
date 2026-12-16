#!/usr/bin/env python3
"""Audit Python dependency readiness for a JFrog-only Docker build."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
import json
import tomllib

ROOT = Path(__file__).resolve().parent.parent

DOCKERFILES = (
    "infra/docker/release/Dockerfile.api",
    "infra/docker/release/Dockerfile.worker",
    "infra/docker/release/Dockerfile.train",
    "infra/docker/release/Dockerfile.validator",
)

PUBLIC_HOSTS = {
    "pypi.org",
    "files.pythonhosted.org",
    "test.pypi.org",
}


def load_env(path: Path) -> dict[str, str]:
    """Read environment values without executing the file."""
    values = {}

    if not path.exists():
        return values

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")

    return values


def url_host(value: str) -> str:
    """Extract the hostname from an artifact URL."""
    return (urlsplit(value).hostname or "").lower()


def audit_lock() -> None:
    """Inspect locked package versions and artifact origins."""
    path = ROOT / "uv.lock"

    print("\n=== PYTHON LOCKFILE ===")

    if not path.is_file():
        print("FAIL: uv.lock is missing")
        return

    with path.open("rb") as stream:
        lock = tomllib.load(stream)

    packages = lock.get("package", [])
    hosts = Counter()
    public_packages = set()
    versions = {}

    for package in packages:
        name = package.get("name", "")
        version = package.get("version", "")
        source = package.get("source", {})

        versions.setdefault(name, set()).add(version)

        urls = []

        if "registry" in source:
            urls.append(source["registry"])

        if "url" in source:
            urls.append(source["url"])

        sdist = package.get("sdist")
        if isinstance(sdist, dict):
            urls.append(sdist.get("url", ""))

        for wheel in package.get("wheels", []):
            if isinstance(wheel, dict):
                urls.append(wheel.get("url", ""))

        for url in urls:
            if not url:
                continue

            host = url_host(url)

            if host:
                hosts[host] += 1

            if host in PUBLIC_HOSTS:
                public_packages.add(name)

    print(f"Locked package entries: {len(packages)}")
    print(f"Unique package names: {len(versions)}")
    print(f"Packages with public sources: {len(public_packages)}")

    print("\nArtifact source hosts:")

    for host, count in hosts.most_common():
        print(f"  {host}: {count}")

    if public_packages:
        print("\nBLOCKED: Public PyPI sources remain in uv.lock")
    else:
        print("\nNOTE: No known public PyPI hosts detected")

    snapshot = {
        name: sorted(items)
        for name, items in sorted(versions.items())
    }

    print("\nVersion snapshot:")
    print(json.dumps(snapshot, indent=2)[:1200])
    print("... (preview limited to 1200 characters)")


def audit_dockerfiles() -> None:
    """Identify build-time locking and separate dependency installs."""
    print("\n=== PYTHON DOCKERFILES ===")

    for filename in DOCKERFILES:
        path = ROOT / filename

        print(f"\n{filename}")

        if not path.is_file():
            print("  FAIL: File missing")
            continue

        content = path.read_text(encoding="utf-8")

        checks = {
            "Re-lock during build": "uv lock" in content,
            "Frozen installation": "--frozen" in content,
            "Locked installation": "--locked" in content,
            "Separate tool installation": "uv tool install" in content,
            "APT package removal": "apt-get purge" in content,
            "Python downloads disabled": "UV_PYTHON_DOWNLOADS=0" in content,
        }

        for label, enabled in checks.items():
            print(f"  {label}: {'YES' if enabled else 'NO'}")


def audit_config() -> None:
    """Report missing JFrog configuration without printing credentials."""
    print("\n=== JFROG CONFIGURATION ===")

    example = load_env(ROOT / ".env.example")
    actual = load_env(ROOT / ".env")

    keys = sorted(
        key for key in example
        if key.startswith("JFROG_")
    )

    print(f"Expected JFrog variables: {len(keys)}")

    missing = []

    for key in keys:
        value = actual.get(key, "")

        if not value or any(
            token in value.upper()
            for token in ("REPLACE_WITH", "CHANGE_ME", "YOUR_JFROG")
        ):
            missing.append(key)

    print(f"Missing or placeholder values: {len(missing)}")

    for key in missing:
        print(f"  MISSING: {key}")

    print("NOTE: Configured values are not proof of registry access")


def main() -> None:
    print("SENTINEL - JFROG PYTHON READINESS AUDIT")
    print("Static inspection only; no network or file changes")

    audit_lock()
    audit_dockerfiles()
    audit_config()

    print("\n=== NEXT ACTION ===")
    print("Configure private registries and prepare one shared lockfile")
    print("Do not start Docker builds until the required checks pass")


if __name__ == "__main__":
    main()
