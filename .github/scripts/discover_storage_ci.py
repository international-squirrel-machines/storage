#!/usr/bin/env python3
"""Discover storage board/firmware CI matrix rows from changed files.

Usage:
  discover_storage_ci.py board --all
  discover_storage_ci.py board --base <sha> --head <sha>
  discover_storage_ci.py board --changed-files file1 file2 ...
  discover_storage_ci.py firmware ...
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

BOARD_ROWS = [
    {
        "variant": "flash-cards",
        "script": "build_flash_cards.py",
        "stem": "ism-flash-cards",
    },
    {
        "variant": "thumbdrives",
        "script": "build_thumbdrives.py",
        "stem": "ism-thumbdrives",
    },
    {
        "variant": "ide",
        "script": "build_ide.py",
        "stem": "ism-ide",
    },
    {
        "variant": "nvme",
        "script": "build_nvme.py",
        "stem": "ism-nvme",
    },
    {
        "variant": "scsi",
        "script": "build_scsi.py",
        "stem": "ism-scsi",
    },
    {
        "variant": "sata",
        "script": "build_sata.py",
        "stem": "ism-sata",
    },
]

FIRMWARE_ROWS = [
    {"variant": "thumbdrives", "target": "ism_thumbdrives"},
    {"variant": "flash-cards", "target": "ism_flash_cards"},
    {"variant": "ide", "target": "ism_ide"},
    {"variant": "nvme", "target": "ism_nvme"},
    {"variant": "scsi", "target": "ism_scsi"},
    {"variant": "sata", "target": "ism_sata"},
]

VARIANT_NAMES = {row["variant"] for row in BOARD_ROWS}

BOARD_SHARED = (
    ".github/workflows/storage-cad.yml",
    ".github/scripts/discover_storage_ci.py",
)

FIRMWARE_SHARED = (
    ".github/workflows/firmware.yml",
    ".github/scripts/discover_storage_ci.py",
)

BOARD_PARTS = {"kicad", "fab"}
FIRMWARE_PARTS = {"firmware"}
DOC_SUFFIXES = {".md", ".txt", ".rst"}


def changed_files_from_git(base: str, head: str) -> list[str]:
    proc = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", "-z", f"{base}...{head}", "--"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
    )
    return [os.fsdecode(path) for path in proc.stdout.split(b"\0") if path]


def _is_doc(path: str) -> bool:
    return Path(path).suffix.lower() in DOC_SUFFIXES


def _variant_of(path: str) -> str | None:
    top = path.split("/", 1)[0]
    return top if top in VARIANT_NAMES else None


def select_board_variants(files: list[str]) -> list[str]:
    if not files:
        return []
    selected: set[str] = set()
    for raw in files:
        norm = raw.replace("\\", "/")
        if _is_doc(norm):
            continue
        if any(norm == s.rstrip("/") or norm.startswith(s) for s in BOARD_SHARED):
            return sorted(VARIANT_NAMES)
        if norm.startswith(".github/scripts/"):
            # Unknown CI helper → rebuild every board.
            return sorted(VARIANT_NAMES)
        variant = _variant_of(norm)
        if variant is None:
            # Unowned non-doc path (e.g. root tooling) → full board matrix.
            return sorted(VARIANT_NAMES)
        parts = Path(norm).parts
        if any(part in BOARD_PARTS for part in parts[1:]):
            selected.add(variant)
            continue
        # shell/, firmware/, or other non-board variant paths: skip for board CI.
    return sorted(selected)


def select_firmware_variants(files: list[str]) -> list[str]:
    if not files:
        return []
    selected: set[str] = set()
    for raw in files:
        norm = raw.replace("\\", "/")
        if _is_doc(norm):
            continue
        if any(norm == s.rstrip("/") or norm.startswith(s) for s in FIRMWARE_SHARED):
            return sorted(VARIANT_NAMES)
        variant = _variant_of(norm)
        if variant is None:
            continue
        parts = Path(norm).parts
        if any(part in FIRMWARE_PARTS for part in parts[1:]):
            selected.add(variant)
    return sorted(selected)


def matrix_for(kind: str, variants: list[str]) -> dict:
    rows = BOARD_ROWS if kind == "board" else FIRMWARE_ROWS
    by_variant = {row["variant"]: row for row in rows}
    if not variants:
        # Placeholder keeps the workflow graph valid when a job is forced on.
        if kind == "board":
            return {
                "include": [
                    {
                        "variant": "__none__",
                        "script": "__none__",
                        "stem": "__none__",
                    }
                ]
            }
        return {"include": [{"variant": "__none__", "target": "__none__"}]}
    return {"include": [by_variant[name] for name in variants]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kind", choices=("board", "firmware"))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--base")
    ap.add_argument("--head")
    ap.add_argument("--changed-files", nargs="*")
    ap.add_argument("--pretty", action="store_true")
    args = ap.parse_args(argv)

    selector = select_board_variants if args.kind == "board" else select_firmware_variants

    if args.all:
        variants = sorted(VARIANT_NAMES)
    elif args.changed_files is not None:
        variants = selector(args.changed_files)
    elif args.base and args.head:
        try:
            changed = changed_files_from_git(args.base, args.head)
        except (OSError, subprocess.CalledProcessError) as error:
            print(f"Could not determine changes; selecting all: {error}", file=sys.stderr)
            variants = sorted(VARIANT_NAMES)
        else:
            variants = selector(changed)
    else:
        variants = sorted(VARIANT_NAMES)

    payload = matrix_for(args.kind, variants)
    if args.pretty:
        print(json.dumps(payload, indent=2))
    else:
        print(json.dumps(payload, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
