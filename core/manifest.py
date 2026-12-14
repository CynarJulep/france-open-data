"""Reproducible SHA-256 manifest helpers for downloaded public datasets."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ManifestEntry:
    """Metadata record for a single downloaded raw dataset file."""

    filename: str
    url: str
    final_url: str
    source_page: str
    producer: str
    millesime: str
    license: str
    bytes: int
    sha256: str
    downloaded_utc: str
    notes: str = ""


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute the lowercase hex SHA-256 digest of a file using streaming reads."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: Path) -> list[dict[str, Any]]:
    """Load manifest entries from a JSON file, returning [] if it does not exist."""
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON list in manifest {path}")
    return data


def upsert_manifest_entry(path: Path, entry: ManifestEntry) -> None:
    """Insert or update a manifest entry keyed by filename, preserving other entries."""
    entries = load_manifest(path)
    record = asdict(entry)
    updated: list[dict[str, Any]] = []
    replaced = False
    for existing in entries:
        if existing.get("filename") == entry.filename:
            updated.append(record)
            replaced = True
        else:
            updated.append(existing)
    if not replaced:
        updated.append(record)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(updated, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
