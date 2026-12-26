#!/usr/bin/env python3
"""Mark one inspected UI screenshot with the project's exact review suffix."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path


SCRATCH_ROOT = Path("/tmp").resolve()


def mark_reviewed(path_text: str) -> dict[str, int | str]:
    requested = Path(path_text)
    if not requested.is_absolute():
        raise ValueError("UI review artifact path must be absolute")
    try:
        original = requested.lstat()
        path = requested.resolve(strict=True)
        path.relative_to(SCRATCH_ROOT)
    except (OSError, ValueError) as error:
        raise ValueError("UI review artifact must be an existing file inside /tmp") from error
    if path == SCRATCH_ROOT or stat.S_ISLNK(original.st_mode) or not stat.S_ISREG(original.st_mode):
        raise ValueError("UI review artifact must be a regular file, not a link or directory")
    if original.st_uid != os.getuid():
        raise ValueError("UI review artifact is not owned by the current user")
    if path.suffix.lower() != ".png" or path.stem.endswith("-revied"):
        raise ValueError("UI review artifact must be an unmarked PNG")

    marked = path.with_name(f"{path.stem}-revied{path.suffix}")
    if marked.exists() or marked.is_symlink():
        raise ValueError(f"reviewed destination already exists: {marked}")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode) or opened.st_uid != os.getuid():
            raise ValueError("UI review artifact changed or is not caller-owned")
        if (opened.st_dev, opened.st_ino) != (original.st_dev, original.st_ino):
            raise ValueError("UI review artifact changed while opening")
        digest = hashlib.sha256()
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
        after = os.fstat(descriptor)
        if (opened.st_size, opened.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("UI review artifact changed while hashing")
    finally:
        os.close(descriptor)

    directory_fd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        current = os.stat(path.name, dir_fd=directory_fd, follow_symlinks=False)
        if (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns) != (
            opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns,
        ):
            raise ValueError("UI review artifact changed after inspection")
        try:
            os.stat(marked.name, dir_fd=directory_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise ValueError(f"reviewed destination already exists: {marked}")
        os.rename(path.name, marked.name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
    finally:
        os.close(directory_fd)

    renamed = marked.lstat()
    if (renamed.st_dev, renamed.st_ino) != (opened.st_dev, opened.st_ino):
        raise ValueError("renamed UI review artifact does not match the inspected file")
    return {
        "reviewed_path": str(marked),
        "size_bytes": opened.st_size,
        "sha256": digest.hexdigest(),
        "owner_uid": opened.st_uid,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="one exact inspected PNG file under /tmp")
    arguments = parser.parse_args()
    try:
        result = mark_reviewed(arguments.path)
    except (OSError, ValueError) as error:
        print(f"cannot mark UI review artifact: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
