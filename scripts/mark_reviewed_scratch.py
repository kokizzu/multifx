#!/usr/bin/env python3
"""Safely add the required -revied suffix to one inspected scratch file."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from cleanup_reviewed_scratch import inspect_scratch_path


def reviewed_destination(path: Path) -> Path:
    if not path.is_file():
        raise ValueError("review marking requires a regular file")
    if path.stem.endswith("-revied"):
        raise ValueError("scratch file already has the -revied suffix")
    return path.with_name(path.stem + "-revied" + path.suffix)


def mark_reviewed_scratch_path(
    path_text: str, expected_size: int, expected_sha256: str,
) -> dict[str, int | str]:
    planned = inspect_scratch_path(path_text)
    if planned["kind"] != "file":
        raise ValueError("review marking requires a regular file")
    if int(planned["size_bytes"]) != expected_size:
        raise ValueError("scratch size differs from the reviewed plan")
    if str(planned["sha256"]) != expected_sha256.lower():
        raise ValueError("scratch SHA-256 differs from the reviewed plan")

    source = Path(str(planned["path"]))
    destination = reviewed_destination(source)
    if destination.exists() or destination.is_symlink():
        raise ValueError("reviewed destination already exists")

    current = source.lstat()
    if (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns) != (
        planned["device"], planned["inode"], planned["filesystem_size_bytes"],
        planned["mtime_ns"],
    ):
        raise ValueError("scratch path changed after the reviewed plan")

    # A hard link creates the destination without replacing a racing file. Both
    # paths are under /tmp, so the link stays on one filesystem.
    try:
        os.link(source, destination, follow_symlinks=False)
    except FileExistsError as error:
        raise ValueError("reviewed destination already exists") from error
    created = destination.lstat()
    try:
        linked = inspect_scratch_path(str(destination))
        if linked["size_bytes"] != expected_size or linked["sha256"] != expected_sha256.lower():
            raise ValueError("reviewed destination changed during rename")
        source.unlink()
    except Exception:
        try:
            current_destination = destination.lstat()
        except FileNotFoundError:
            pass
        else:
            if (current_destination.st_dev, current_destination.st_ino) == (created.st_dev, created.st_ino):
                destination.unlink()
        raise

    return {
        "source": str(source),
        "reviewed_path": str(destination),
        "size_bytes": expected_size,
        "sha256": expected_sha256.lower(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="mode", required=True)
    plan = subparsers.add_parser("plan", help="inspect one exact scratch file and proposed reviewed path")
    plan.add_argument("path")
    apply = subparsers.add_parser("apply", help="mark one exact reviewed scratch file")
    apply.add_argument("path")
    apply.add_argument("--expected-size", type=int, required=True)
    apply.add_argument("--expected-sha256", required=True)
    args = parser.parse_args()

    try:
        inspected = inspect_scratch_path(args.path)
        if inspected["kind"] != "file":
            raise ValueError("review marking requires a regular file")
        source = Path(str(inspected["path"]))
        destination = reviewed_destination(source)
        if destination.exists() or destination.is_symlink():
            raise ValueError("reviewed destination already exists")
        if args.mode == "plan":
            inspected["reviewed_path"] = str(destination)
            print(json.dumps(inspected, indent=2))
            return 0
        result = mark_reviewed_scratch_path(
            args.path, args.expected_size, args.expected_sha256,
        )
    except (OSError, ValueError) as error:
        print(f"review marking failed: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
