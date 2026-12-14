"""Download and normalize DEPP IPS (ap2023) and IVAC datasets."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

import polars as pl

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core import referentiels
from core.download import download_file
from core.manifest import ManifestEntry, sha256_file, upsert_manifest_entry

ANALYSIS_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ANALYSIS_DIR / "data" / "raw"
PROCESSED_DIR = ANALYSIS_DIR / "data" / "processed"
MANIFEST_PATH = ANALYSIS_DIR / "MANIFEST.json"
CORE_PROCESSED = ROOT_DIR / "core" / "data" / "processed"

DATASETS = [
    {
        "filename": "ips_colleges_ap2023.csv",
        "url": "https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-ips-colleges-ap2023/exports/csv?use_labels=true",
        "source_page": "https://data.education.gouv.fr/explore/dataset/fr-en-ips-colleges-ap2023/",
        "producer": "DEPP (Ministère de l'Éducation nationale)",
        "millesime": "Rentrées 2023-2024 à 2025-2026",
        "license": "Licence Ouverte v2.0 (data.education.gouv.fr; le harvest data.gouv.fr indique notspecified)",
        "notes": "Export CSV avec libellés (use_labels=true). Rupture de série en 2022.",
    },
    {
        "filename": "ivac_colleges.csv",
        "url": "https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/fr-en-indicateurs-valeur-ajoutee-colleges/exports/csv?use_labels=true",
        "source_page": "https://data.education.gouv.fr/explore/dataset/fr-en-indicateurs-valeur-ajoutee-colleges/",
        "producer": "DEPP (Ministère de l'Éducation nationale)",
        "millesime": "Sessions 2022 à 2025",
        "license": "Licence Ouverte v2.0",
        "notes": "Indicateurs de valeur ajoutée des collèges (IVAC). Ne contient pas le code commune INSEE.",
    },
]


def _ensure_referentials() -> None:
    required = ["cog_commune.parquet", "filosofi.parquet", "qpv_commune.parquet"]
    if any(not (CORE_PROCESSED / name).exists() for name in required):
        referentiels.main()


def _ensure_downloaded(spec: dict[str, str], *, force: bool = False) -> Path:
    dest = RAW_DIR / spec["filename"]
    if dest.exists() and not force:
        upsert_manifest_entry(
            MANIFEST_PATH,
            ManifestEntry(
                filename=spec["filename"],
                url=spec["url"],
                final_url=spec["url"],
                source_page=spec["source_page"],
                producer=spec["producer"],
                millesime=spec["millesime"],
                license=spec["license"],
                bytes=dest.stat().st_size,
                sha256=sha256_file(dest),
                downloaded_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                notes=spec["notes"],
            ),
        )
        return dest

    final_url, size_bytes, digest = download_file(spec["url"], dest)
    upsert_manifest_entry(
        MANIFEST_PATH,
        ManifestEntry(
            filename=spec["filename"],
            url=spec["url"],
            final_url=final_url,
            source_page=spec["source_page"],
            producer=spec["producer"],
            millesime=spec["millesime"],
            license=spec["license"],
            bytes=size_bytes,
            sha256=digest,
            downloaded_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            notes=spec["notes"],
        ),
    )
    return dest


def _to_float(col_name: str) -> pl.Expr:
    return (
        pl.col(col_name)
        .cast(pl.Utf8)
        .str.strip_chars()
        .str.replace(",", ".")
        .cast(pl.Float64, strict=False)
    )


def _process_ips(raw_path: Path) -> Path:
    df = pl.read_csv(raw_path, separator=";", infer_schema=False, encoding="utf8")
    out_df = df.select(
        [
            pl.col("Année scolaire").str.strip_chars().alias("annee_scolaire"),
            pl.col("Code région Insee").str.strip_chars().alias("code_region"),
            pl.col("Libellé région académique").str.strip_chars().alias("region"),
            pl.col("Code académie").str.strip_chars().alias("code_academie"),
            pl.col("Libellé académie").str.strip_chars().alias("academie"),
            pl.col("Code département").str.strip_chars().alias("code_dep"),
            pl.col("Libellé département").str.strip_chars().alias("departement"),
            pl.col("Code commune Insee").str.strip_chars().str.zfill(5).alias("code_commune"),
            pl.col("Libellé commune").str.strip_chars().alias("commune"),
            pl.col("UAI").str.strip_chars().str.to_uppercase().alias("uai"),
            pl.col("Nom de l'établissement").str.strip_chars().alias("nom_etablissement"),
            pl.col("Secteur").str.strip_chars().str.to_lowercase().alias("secteur"),
            _to_float("IPS").alias("ips"),
            _to_float("Ecart type de l'IPS").alias("ecart_type_ips"),
        ]
    )
    out = PROCESSED_DIR / "ips_colleges.parquet"
    out_df.write_parquet(out)
    return out


def _process_ivac(raw_path: Path) -> Path:
    df = pl.read_csv(raw_path, separator=";", infer_schema=False, encoding="utf8")
    out_df = df.select(
        [
            pl.col("Session").str.strip_chars().cast(pl.Int64, strict=False).alias("session"),
            pl.col("UAI").str.strip_chars().str.to_uppercase().alias("uai"),
            pl.col("Nom de l'établissement").str.strip_chars().alias("nom_etablissement"),
            pl.col("Secteur").str.strip_chars().str.to_uppercase().alias("secteur"),
            pl.col("Académie").str.strip_chars().alias("academie"),
            pl.col("Département").str.strip_chars().alias("departement"),
            _to_float("Nb candidats G").cast(pl.Int64, strict=False).alias("nb_candidats_g"),
            _to_float("Taux de réussite G").alias("taux_reussite_g"),
            _to_float("VA du taux de réussite G").alias("va_taux_reussite_g"),
            _to_float("Note à l'écrit G").alias("note_ecrit_g"),
            _to_float("VA de la note G").alias("va_note_ecrit_g"),
            _to_float("Taux d'accès 6eme 3eme").alias("taux_acces_6eme_3eme"),
        ]
    )
    out = PROCESSED_DIR / "ivac.parquet"
    out_df.write_parquet(out)
    return out


def main(*, force: bool = False) -> None:
    """Ensure referentials, download DEPP files, and write clean Parquet tables."""
    _ensure_referentials()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    paths = {spec["filename"]: _ensure_downloaded(spec, force=force) for spec in DATASETS}
    ips_out = _process_ips(paths["ips_colleges_ap2023.csv"])
    ivac_out = _process_ivac(paths["ivac_colleges.csv"])
    print(f"DEPP datasets ready: {ips_out.name}, {ivac_out.name} (manifest: {MANIFEST_PATH})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest DEPP IPS and IVAC datasets.")
    parser.add_argument("--force", action="store_true", help="Re-download raw files.")
    args = parser.parse_args()
    main(force=args.force)
