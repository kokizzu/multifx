#!/usr/bin/env python3
"""Fetch and checksum the pinned official Goose compiler into /tmp only."""

from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys
import tarfile
import tempfile
import urllib.request
import zipfile


TAG = "v2026.5"
API_URL = f"https://api.github.com/repos/aardappel/goose/releases/tags/{TAG}"
DEST = Path(f"/tmp/multifx-goose-{TAG}")
USER_AGENT = "multifx-language-benchmark/1.0"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def safe_relative(name: str) -> Path:
    relative = PurePosixPath(name)
    if relative.is_absolute() or ".." in relative.parts:
        raise RuntimeError(f"unsafe archive path: {name!r}")
    return Path(*relative.parts)


def unpack_safely(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True)
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as zipped:
            for info in zipped.infolist():
                relative = safe_relative(info.filename)
                target = destination / relative
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with zipped.open(info) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
                mode = info.external_attr >> 16
                if mode:
                    target.chmod(mode & 0o777)
        return

    try:
        tar = tarfile.open(archive, "r:*")
    except tarfile.TarError as exc:
        raise RuntimeError(f"unsupported Goose release archive: {archive.name}") from exc
    with tar:
        for member in tar.getmembers():
            relative = safe_relative(member.name)
            target = destination / relative
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile():
                raise RuntimeError(f"unsupported non-file archive member: {member.name!r}")
            target.parent.mkdir(parents=True, exist_ok=True)
            source = tar.extractfile(member)
            if source is None:
                raise RuntimeError(f"could not read archive member: {member.name!r}")
            with source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
            target.chmod(stat.S_IMODE(member.mode))


def release_assets() -> tuple[dict[str, object], dict[str, object] | None]:
    release = json.loads(fetch(API_URL))
    if release.get("tag_name") != TAG:
        raise RuntimeError(f"expected {TAG}, received {release.get('tag_name')!r}")
    assets = release.get("assets")
    if not isinstance(assets, list):
        raise RuntimeError("release metadata has no asset list")
    archive = next(
        (
            asset
            for asset in assets
            if isinstance(asset, dict)
            and "linux" in str(asset.get("name", "")).lower()
            and any(token in str(asset.get("name", "")).lower() for token in ("x86_64", "x64", "amd64"))
            and str(asset.get("name", "")).lower().endswith((".tar.gz", ".tar.xz", ".tar.bz2", ".zip"))
        ),
        None,
    )
    if not archive:
        names = [str(asset.get("name", "")) for asset in assets if isinstance(asset, dict)]
        raise RuntimeError(f"no Linux x86_64 Goose archive found among {names}")
    sums = next(
        (
            asset
            for asset in assets
            if isinstance(asset, dict)
            and "sha256sums" in str(asset.get("name", "")).lower()
        ),
        None,
    )
    return archive, sums


def verify_digest(archive_data: bytes, asset: dict[str, object], sums_asset: dict[str, object] | None) -> None:
    expected = str(asset.get("digest", ""))
    if expected.startswith("sha256:"):
        expected = expected.split(":", 1)[1]
    if not expected and sums_asset:
        sums_text = fetch(str(sums_asset["browser_download_url"])).decode("utf-8")
        name = str(asset["name"])
        for line in sums_text.splitlines():
            fields = line.split()
            if len(fields) >= 2 and fields[-1].lstrip("*") == name:
                expected = fields[0]
                break
    actual = hashlib.sha256(archive_data).hexdigest()
    if len(expected) != 64 or actual.lower() != expected.lower():
        raise RuntimeError(
            f"release SHA-256 verification failed for {asset.get('name')}: "
            f"expected {expected or '<missing>'}, got {actual}"
        )


def main() -> int:
    if DEST.exists():
        raise RuntimeError(f"destination already exists; refusing to overwrite: {DEST}")
    archive_asset, sums_asset = release_assets()
    archive_url = str(archive_asset["browser_download_url"])
    print(f"Downloading official aardappel/goose {TAG} Linux x86_64 release")
    payload = fetch(archive_url)
    verify_digest(payload, archive_asset, sums_asset)

    with tempfile.TemporaryDirectory(prefix="multifx-goose-install-", dir="/tmp") as temp:
        temp_path = Path(temp)
        archive = temp_path / str(archive_asset["name"])
        archive.write_bytes(payload)
        unpacked = temp_path / "unpacked"
        unpack_safely(archive, unpacked)
        binaries = [
            path
            for path in unpacked.rglob("goose")
            if path.is_file() and os.access(path, os.X_OK)
        ]
        if len(binaries) != 1:
            raise RuntimeError(f"expected one executable Goose compiler, found {len(binaries)}")
        shutil.copytree(unpacked, DEST)
        binary = DEST / binaries[0].relative_to(unpacked)
        check = subprocess_run([str(binary), "toolchain", "--json"])
        if "compiler" not in check.lower() and '"cc"' not in check.lower():
            raise RuntimeError(f"downloaded binary failed Goose compiler validation: {check[:300]}")
        version = subprocess_run([str(binary), "version"])
        print(f"Verified SHA-256 and compiler identity: {version.strip()}")
        print(f"Temporary toolchain: {binary}")
    return 0


def subprocess_run(args: list[str]) -> str:
    import subprocess

    completed = subprocess.run(args, text=True, capture_output=True, check=False)
    if completed.returncode:
        raise RuntimeError(
            f"compiler validation failed ({completed.returncode}): "
            f"{completed.stderr.strip() or completed.stdout.strip()}"
        )
    return completed.stdout


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, urllib.error.URLError) as exc:
        print(f"Goose bootstrap failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
