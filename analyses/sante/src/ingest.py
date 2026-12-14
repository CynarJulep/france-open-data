"""Download and normalize DREES APL (general practitioners, 2022-2024) into tidy Parquet."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import sys

import openpyxl
import polars as pl

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core import referentiels  # noqa: E402
from core.download import download_file  # noqa: E402
from core.manifest import ManifestEntry, sha256_file, upsert_manifest_entry  # noqa: E402

ANALYSIS_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ANALYSIS_DIR / "data" / "raw"
PROCESSED_DIR = ANALYSIS_DIR / "data" / "processed"
MANIFEST_PATH = ANALYSIS_DIR / "MANIFEST.json"
CORE_PROCESSED = ROOT_DIR / "core" / "data" / "processed"

EXCEL_SPEC = {
    "filename": "apl_medecins_generalistes.xlsx",
    "url": "https://data.drees.solidarites-sante.gouv.fr/api/v2/catalog/datasets/530_l-accessibilite-potentielle-localisee-apl/attachments/indicateur_d_apl_aux_medecins_generalistes_xlsx",
    "source_page": "https://www.data.gouv.fr/datasets/accessibilite-potentielle-localisee-apl-aux-professionnels-de-sante",
    "producer": "DREES (OSAM / BPS)",
    "millesime": "2022–2024",
    "license": "Licence Ouverte v2.0",
    "notes": "Indicateur d'APL aux médecins généralistes (feuilles APL 2022, APL 2023, APL 2024). Champ : France hors Mayotte.",
}

INSEE_CODE_RE = re.compile(r"^(?:\d{5}|2[AB]\d{3})$")


def _ensure_referentials() -> None:
    required = ["cog_commune.parquet", "filosofi.parquet", "qpv_commune.parquet"]
    if any(not (CORE_PROCESSED / name).exists() for name in required):
        referentiels.main()


def _ensure_downloaded(*, force: bool = False) -> Path:
    dest = RAW_DIR / EXCEL_SPEC["filename"]
    if dest.exists() and not force:
        upsert_manifest_entry(
            MANIFEST_PATH,
            ManifestEntry(
                filename=EXCEL_SPEC["filename"],
                url=EXCEL_SPEC["url"],
                final_url=EXCEL_SPEC["url"],
                source_page=EXCEL_SPEC["source_page"],
                producer=EXCEL_SPEC["producer"],
                millesime=EXCEL_SPEC["millesime"],
                license=EXCEL_SPEC["license"],
                bytes=dest.stat().st_size,
                sha256=sha256_file(dest),
                downloaded_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                notes=EXCEL_SPEC["notes"],
            ),
        )
        return dest

    final_url, size_bytes, digest = download_file(EXCEL_SPEC["url"], dest)
    upsert_manifest_entry(
        MANIFEST_PATH,
        ManifestEntry(
            filename=EXCEL_SPEC["filename"],
            url=EXCEL_SPEC["url"],
            final_url=final_url,
            source_page=EXCEL_SPEC["source_page"],
            producer=EXCEL_SPEC["producer"],
            millesime=EXCEL_SPEC["millesime"],
            license=EXCEL_SPEC["license"],
            bytes=size_bytes,
            sha256=digest,
            downloaded_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            notes=EXCEL_SPEC["notes"],
        ),
    )
    return dest


def _as_float(val: object) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    text = str(val).strip().replace(",", ".")
    if not text or text.lower() in {"nd", "nc", "na", "nan", "-"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _parse_excel(xlsx_path: Path) -> Path:
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    records: list[dict[str, object]] = []
    try:
        for year in (2022, 2023, 2024):
            sheet_name = f"APL {year}"
            if sheet_name not in wb.sheetnames:
                raise KeyError(f"Expected sheet {sheet_name!r} in {xlsx_path}")
            ws = wb[sheet_name]
            for row in ws.iter_rows(min_row=11, values_only=True):
                raw_code = row[0] if len(row) > 0 else None
                if raw_code is None:
                    continue
                code = str(raw_code).strip().upper()
                if code.isdigit() and len(code) < 5:
                    code = code.zfill(5)
                if not INSEE_CODE_RE.match(code):
                    continue

                commune = str(row[1]).strip() if len(row) > 1 and row[1] is not None else None
                records.append(
                    {
                        "millesime": year,
                        "code_commune": code,
                        "commune": commune,
                        "apl_mg": _as_float(row[2] if len(row) > 2 else None),
                        "apl_mg_65_ou_moins": _as_float(row[3] if len(row) > 3 else None),
                        "apl_mg_62_ou_moins": _as_float(row[4] if len(row) > 4 else None),
                        "apl_mg_60_ou_moins": _as_float(row[5] if len(row) > 5 else None),
                        "pop_standardisee": _as_float(row[6] if len(row) > 6 else None),
                        "pop_totale": _as_float(row[7] if len(row) > 7 else None),
                    }
                )
    finally:
        wb.close()

    df = pl.DataFrame(
        records,
        schema={
            "millesime": pl.Int64,
            "code_commune": pl.Utf8,
            "commune": pl.Utf8,
            "apl_mg": pl.Float64,
            "apl_mg_65_ou_moins": pl.Float64,
            "apl_mg_62_ou_moins": pl.Float64,
            "apl_mg_60_ou_moins": pl.Float64,
            "pop_standardisee": pl.Float64,
            "pop_totale": pl.Float64,
        },
    )
    out = PROCESSED_DIR / "apl_mg.parquet"
    df.write_parquet(out)
    return out


def main(*, force: bool = False) -> None:
    """Ensure referentials, download DREES Excel, and write tidy Parquet."""
    _ensure_referentials()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    xlsx_path = _ensure_downloaded(force=force)
    out_path = _parse_excel(xlsx_path)
    print(f"DREES APL ready: {out_path.name} (manifest: {MANIFEST_PATH})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest DREES APL general practitioners dataset.")
    parser.add_argument("--force", action="store_true", help="Re-download raw Excel.")
    args = parser.parse_args()
    main(force=args.force)
