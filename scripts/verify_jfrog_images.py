#!/usr/bin/env python3
"""Inspect JFrog Docker image mappings and optional registry availability."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent

IMAGE_KEYS = (
    "JFROG_PYTHON_BASE_IMAGE",
    "JFROG_UV_TOOL_IMAGE",
    "JFROG_NODE_BASE_IMAGE",
    "JFROG_NGINX_BASE_IMAGE",
)


def load_env(path: Path) -> dict[str, str]:
    """Read environment configuration without executing shell commands."""
    values: dict[str, str] = {}

    if not path.is_file():
        return values

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")

    return values


def is_private_image(image: str) -> bool:
    """Validate the known internal Docker Registry host."""
    if not image or any(char.isspace() for char in image):
        return False

    if "://" in image or "@" in image:
        return False

    registry = image.split("/", 1)[0].split(":")[0].lower()

    return registry == "mirror.artifactory.elta.iai"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)

    mode = parser.add_mutually_exclusive_group(required=True)

    mode.add_argument(
        "--list",
        action="store_true",
        help="Show image mappings without network requests",
    )

    mode.add_argument(
        "--check",
        action="store_true",
        help="Inspect Docker Registry metadata without pulling image layers",
    )

    args = parser.parse_args()

    example = load_env(ROOT / ".env.example")
    actual = load_env(ROOT / ".env")

    keys = list(IMAGE_KEYS)
    keys.extend(sorted(
        key for key in example
        if key.startswith("JFROG_IMAGE_")
    ))

    if len(keys) != 19 or len(set(keys)) != 19:
        print(f"FAIL: Expected 19 Docker image keys, found {len(keys)}")
        return 2

    missing = 0
    invalid = 0
    failed = 0

    print(f"Mode: {'CHECK' if args.check else 'LIST'}")
    print(f"Configuration: {'.env' if actual else '.env.example'}")
    print()

    for key in keys:
        image = actual.get(key, example.get(key, ""))

        if not image:
            print(f"MISSING: {key}")
            missing += 1
            continue

        if not is_private_image(image):
            print(f"INVALID PRIVATE REGISTRY: {key}")
            invalid += 1
            continue

        if args.list:
            print(f"{key}={image}")
            continue

        try:
            result = subprocess.run(
                ["docker", "buildx", "imagetools", "inspect", image],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            print(f"FAIL: {key} (Docker unavailable or timeout)")
            failed += 1
            continue

        if result.returncode == 0:
            print(f"PASS: {key}")
        else:
            print(f"FAIL: {key} (registry, permissions, image or tag)")
            failed += 1

    print()
    print(f"Total image keys: {len(keys)}")
    print(f"Missing: {missing}")
    print(f"Invalid registry: {invalid}")

    if args.check:
        print(f"Registry checks failed: {failed}")

    if missing or invalid or failed:
        print("RESULT: NOT READY FOR BUILD")
        return 1

    print("RESULT: IMAGE CONFIGURATION CHECK PASSED")

    if args.list:
        print("NOTE: Image availability has not been verified")
    else:
        print("NOTE: Metadata only; image layers and builds not verified")

    return 0


if __name__ == "__main__":
    sys.exit(main())
