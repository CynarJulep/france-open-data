"""Data quality, secrecy filter, unit-of-account, and SQL tests for SSMSI."""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from analyses.securite.src.run_queries import get_connection

ANALYSIS_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = ANALYSIS_DIR.parent.parent
PROCESSED_DIR = ANALYSIS_DIR / "data" / "processed"
CORE_PROCESSED = ROOT_DIR / "core" / "data" / "processed"
SQL_DIR = ANALYSIS_DIR / "sql"
FIG_DIR = ANALYSIS_DIR / "outputs" / "figures"

PROCESSED_READY = all(
    p.exists()
    for p in [
        PROCESSED_DIR / "ssmsi_com.parquet",
        PROCESSED_DIR / "ssmsi_dep.parquet",
        CORE_PROCESSED / "cog_commune.parquet",
        CORE_PROCESSED / "filosofi.parquet",
        CORE_PROCESSED / "qpv_commune.parquet",
    ]
)


def test_sql_files_and_figures_exist() -> None:
    sql_files = sorted(SQL_DIR.glob("*.sql"))
    assert len(sql_files) == 5
    for name in [
        "01_qa_couverture.sql",
        "02_concentration_communes_2025.sql",
        "03_evolution_nationale_2016_2025.sql",
        "04_cambriolages_logements_2025.sql",
        "05_territoire_pauvrete_qpv_2025.sql",
    ]:
        assert (SQL_DIR / name).is_file()

    for name in [
        "01_concentration_communes_2025.png",
        "02_evolution_indicateurs_2016_2025.png",
        "03_taux_qpv_2025.png",
    ]:
        fig = FIG_DIR / name
        assert fig.is_file(), f"Missing figure: {name}"
        assert fig.stat().st_size > 10_000, f"Figure too small: {name}"


@pytest.mark.skipif(not PROCESSED_READY, reason="Processed Parquet files not present locally")
def test_secrecy_and_units_of_account() -> None:
    con = get_connection()
    try:
        qa = con.sql((SQL_DIR / "01_qa_couverture.sql").read_text(encoding="utf-8")).fetchall()[0]
        # total_com_rows, rows_diff, rows_ndiff, ndiff_non_null_nombre, n_indicateurs_com, n_unites_compte_com
        assert qa[0] >= 5_000_000
        assert qa[1] > 2_000_000
        assert qa[2] > 2_000_000
        assert qa[3] == 0, "ndiff rows must never have imputed nombre"
        assert qa[4] == 15
        assert qa[5] == 5

        for sql_file in sorted(SQL_DIR.glob("*.sql")):
            rows = con.sql(sql_file.read_text(encoding="utf-8")).fetchall()
            assert len(rows) > 0, f"{sql_file.name} returned 0 rows"
    finally:
        con.close()
