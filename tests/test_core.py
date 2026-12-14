"""Smoke tests for the france-open-data toolkit structure and core helpers."""

from __future__ import annotations

from pathlib import Path

import duckdb

from core.manifest import ManifestEntry, load_manifest, sha256_file, upsert_manifest_entry

ROOT = Path(__file__).resolve().parents[1]


def test_required_files_exist() -> None:
    expected = [
        "README.md",
        "LICENSE",
        ".gitignore",
        "pyproject.toml",
        ".github/workflows/ci.yml",
        "core/__init__.py",
        "core/download.py",
        "core/manifest.py",
        "core/referentiels.py",
        "analyses/education/README.md",
        "analyses/education/SOURCES.md",
        "analyses/education/src/ingest.py",
        "analyses/education/src/run_queries.py",
        "analyses/education/src/make_figures.py",
        "web/index.html",
        "web/style.css",
        "web/app.js",
    ]
    for rel_path in expected:
        assert (ROOT / rel_path).is_file(), f"Missing expected file: {rel_path}"


def test_gitignore_protects_raw_data_and_local_agent_files() -> None:
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "data/raw/" in gitignore
    assert "*.ods" in gitignore
    assert "AGENTS.md" in gitignore


def test_manifest_round_trip(tmp_path: Path) -> None:
    sample = tmp_path / "sample.csv"
    sample.write_text("col_a,col_b\n1,2\n", encoding="utf-8")
    digest = sha256_file(sample)
    assert len(digest) == 64

    manifest_path = tmp_path / "MANIFEST.json"
    assert load_manifest(manifest_path) == []

    entry = ManifestEntry(
        filename="sample.csv",
        url="https://example.gouv.fr/sample.csv",
        final_url="https://example.gouv.fr/sample.csv",
        source_page="https://example.gouv.fr/dataset",
        producer="INSEE",
        millesime="2026",
        license="Licence Ouverte v2.0",
        bytes=sample.stat().st_size,
        sha256=digest,
        downloaded_utc="2026-12-14T18:00:00Z",
    )
    upsert_manifest_entry(manifest_path, entry)
    loaded = load_manifest(manifest_path)
    assert len(loaded) == 1
    assert loaded[0]["sha256"] == digest


def test_duckdb_executes_select_one() -> None:
    con = duckdb.connect(":memory:")
    assert con.execute("SELECT 1").fetchone() == (1,)
    con.close()
