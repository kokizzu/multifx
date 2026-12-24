#!/usr/bin/env python3
"""Safely remove an explicitly reviewed, caller-owned scratch file or empty directory."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path


SCRATCH_ROOT = Path("/tmp").resolve()


def inspect_scratch_path(path_text: str) -> dict[str, int | str]:
    requested = Path(path_text)
    if not requested.is_absolute():
        raise ValueError("scratch path must be absolute")
    try:
        path_stat = requested.lstat()
    except OSError as error:
        raise ValueError(f"cannot inspect scratch path: {error}") from error
    if stat.S_ISLNK(path_stat.st_mode) or not (
        stat.S_ISREG(path_stat.st_mode) or stat.S_ISDIR(path_stat.st_mode)
    ):
        raise ValueError("scratch path must be a regular file or empty directory, not a link")

    try:
        path = requested.resolve(strict=True)
        path.relative_to(SCRATCH_ROOT)
    except (OSError, ValueError) as error:
        raise ValueError("scratch path must resolve inside /tmp") from error
    if path == SCRATCH_ROOT:
        raise ValueError("scratch path must name a file or directory inside /tmp")
    if path_stat.st_uid != os.getuid():
        raise ValueError("scratch path is not owned by the current user")

    if stat.S_ISDIR(path_stat.st_mode):
        try:
            with os.scandir(path) as entries:
                if next(entries, None) is not None:
                    raise ValueError("scratch directory must be empty before removal")
        except OSError as error:
            raise ValueError(f"cannot inspect scratch directory: {error}") from error
        return {
            "path": str(path),
            "kind": "empty_directory",
            "size_bytes": 0,
            "filesystem_size_bytes": path_stat.st_size,
            "sha256": hashlib.sha256(b"").hexdigest(),
            "owner_uid": path_stat.st_uid,
            "mode": oct(stat.S_IMODE(path_stat.st_mode)),
            "mtime_ns": path_stat.st_mtime_ns,
            "device": path_stat.st_dev,
            "inode": path_stat.st_ino,
        }

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise ValueError(f"cannot open scratch file safely: {error}") from error
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            raise ValueError("scratch path changed and is no longer a regular file")
        if opened.st_uid != os.getuid():
            raise ValueError("scratch file is not owned by the current user")
        if (opened.st_dev, opened.st_ino) != (path_stat.st_dev, path_stat.st_ino):
            raise ValueError("scratch path changed while it was being inspected")

        digest = hashlib.sha256()
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
        after = os.fstat(descriptor)
        if (opened.st_size, opened.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("scratch file changed while its digest was being computed")
    finally:
        os.close(descriptor)

    return {
        "path": str(path),
        "kind": "file",
        "size_bytes": opened.st_size,
        "filesystem_size_bytes": opened.st_size,
        "sha256": digest.hexdigest(),
        "owner_uid": opened.st_uid,
        "mode": oct(stat.S_IMODE(opened.st_mode)),
        "mtime_ns": opened.st_mtime_ns,
        "device": opened.st_dev,
        "inode": opened.st_ino,
    }


def remove_reviewed_scratch_path(
    path_text: str, expected_size: int, expected_sha256: str,
) -> dict[str, int | str]:
    reviewed = inspect_scratch_path(path_text)
    if expected_size < 0 or reviewed["size_bytes"] != expected_size:
        raise ValueError("scratch size differs from the reviewed plan")
    if reviewed["sha256"] != expected_sha256.lower():
        raise ValueError("scratch SHA-256 differs from the reviewed plan")

    path = Path(str(reviewed["path"]))
    current = path.lstat()
    if (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns) != (
        reviewed["device"], reviewed["inode"], reviewed["filesystem_size_bytes"],
        reviewed["mtime_ns"],
    ):
        raise ValueError("scratch path changed after the reviewed plan")
    if reviewed["kind"] == "empty_directory":
        try:
            with os.scandir(path) as entries:
                if next(entries, None) is not None:
                    raise ValueError("scratch directory is no longer empty")
        except OSError as error:
            raise ValueError(f"cannot recheck scratch directory: {error}") from error
        path.rmdir()
    else:
        path.unlink()
    return {
        "removed": str(path),
        "kind": reviewed["kind"],
        "size_bytes": reviewed["size_bytes"],
        "sha256": reviewed["sha256"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="mode", required=True)
    plan = subparsers.add_parser("plan", help="inspect one exact scratch file")
    plan.add_argument("path")
    apply = subparsers.add_parser("apply", help="remove the exact reviewed file")
    apply.add_argument("path")
    apply.add_argument("--expected-size", type=int, required=True)
    apply.add_argument("--expected-sha256", required=True)
    arguments = parser.parse_args()

    try:
        if arguments.mode == "plan":
            result = inspect_scratch_path(arguments.path)
        else:
            result = remove_reviewed_scratch_path(
                arguments.path, arguments.expected_size, arguments.expected_sha256,
            )
    except (OSError, ValueError) as error:
        print(f"scratch cleanup failed: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
