#!/usr/bin/env python3
"""Print repository identity and exact local change paths for research work."""

from __future__ import annotations

import subprocess
from urllib.parse import urlsplit, urlunsplit


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], check=False, capture_output=True, text=True
    )
    if result.returncode:
        return f"<error {result.returncode}: {result.stderr.strip()}>"
    return result.stdout.strip()


def redact_remote(remote: str) -> str:
    if not remote or remote.startswith("<error"):
        return remote
    if "://" not in remote:
        return remote
    parsed = urlsplit(remote)
    host = parsed.hostname or ""
    if parsed.port:
        host += f":{parsed.port}"
    return urlunsplit((parsed.scheme, host, parsed.path, parsed.query, parsed.fragment))


def main() -> None:
    print(f"branch: {git('branch', '--show-current')}")
    print(f"head: {git('rev-parse', 'HEAD')}")
    print(f"origin: {redact_remote(git('remote', 'get-url', 'origin'))}")
    print(f"upstream: {git('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}')}")
    print("status:")
    status = git("status", "--short", "--branch")
    print(status if status else "<clean>")
    print("changed paths:")
    paths = git("status", "--porcelain=v1", "-z")
    if not paths:
        print("<none>")
    else:
        for record in paths.split("\0"):
            if record:
                print(record)


if __name__ == "__main__":
    main()
