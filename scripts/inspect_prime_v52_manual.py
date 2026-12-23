#!/usr/bin/env python3
"""Fetch and extract only the relevant pages from the official Prime v5.2 guide."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path


URL = (
    "https://cdn.inmusicbrands.com/Software/SGEE/52/"
    "HeadRush%20Prime%20-%20User%20Guide%20-%20v5.2.0.pdf"
)
TERMS = ("Spring Guru", "Kill Seq", "Splicer", "Hybrid Synth", "Electric Piano", "DB-33 Organ")
REFERENCE_PAGES = range(22, 31)
MAX_BYTES = 50 * 1024 * 1024


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="multifx-prime-v52-") as directory:
        pdf_path = Path(directory) / "prime-v5.2-user-guide.pdf"
        digest = hashlib.sha256()
        total = 0
        request = urllib.request.Request(URL, headers={"User-Agent": "multifx-research/1.0"})
        with urllib.request.urlopen(request, timeout=45) as response, pdf_path.open("wb") as output:
            content_type = response.headers.get("Content-Type", "")
            if "pdf" not in content_type.lower() and "octet-stream" not in content_type.lower():
                raise SystemExit(f"Expected official PDF, received Content-Type {content_type!r}")
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_BYTES:
                    raise SystemExit(f"Official guide exceeds the {MAX_BYTES}-byte safety limit")
                digest.update(chunk)
                output.write(chunk)

        info = subprocess.run(
            ["pdfinfo", str(pdf_path)], check=True, capture_output=True, text=True,
        )
        result = subprocess.run(
            ["pdftotext", "-layout", str(pdf_path), "-"],
            check=True,
            capture_output=True,
            text=True,
        )
        pages = result.stdout.split("\f")
        page_count = next(
            (line.split(":", 1)[1].strip() for line in info.stdout.splitlines() if line.startswith("Pages:")),
            "unknown",
        )
        print("Source: HeadRush official Downloads listing, Prime User Guide 5.2")
        print(f"URL: {URL}")
        print(f"Downloaded bytes: {total}")
        print(f"SHA-256: {digest.hexdigest()}")
        print(f"PDF pages: {page_count}; extracted characters: {len(result.stdout)}")
        print(f"OCR tools: pdftoppm={shutil.which('pdftoppm')}, tesseract={shutil.which('tesseract')}")
        matched = 0
        for page_number, page in enumerate(pages, start=1):
            hits = [term for term in TERMS if term.casefold() in page.casefold()]
            if not hits and page_number not in REFERENCE_PAGES:
                continue
            matched += len(hits)
            label = ", ".join(hits) if hits else "generic control-operation reference"
            print(f"\n===== PDF page {page_number}; {label} =====")
            print(page.strip())
        if not matched:
            nonempty = [(number, page.strip()) for number, page in enumerate(pages, start=1) if page.strip()]
            print(f"No named Prime effects found in extracted text; {len(nonempty)} pages have text.")
            for page_number, page in nonempty[:5]:
                print(f"\n===== Text preview, PDF page {page_number} =====")
                print(page[:1800])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
