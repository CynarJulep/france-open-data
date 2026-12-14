"""Data quality, parsing, weighting, and SQL tests for the DREES APL analysis."""

from __future__ import annotations

from pathlib import Path
import re
import sys

import polars as pl
import pytest

ANALYSIS_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = ANALYSIS_DIR.parent.parent
PROCESSED_DIR = ANALYSIS_DIR / "data" / "processed"
CORE_PROCESSED = ROOT_DIR / "core" / "data" / "processed"
SQL_DIR = ANALYSIS_DIR / "sql"
FIG_DIR = ANALYSIS_DIR / "outputs" / "figures"

PROCESSED_READY = all(
    p.exists()
    for p in [
        PROCESSED_DIR / "apl_mg.parquet",
        CORE_PROCESSED / "cog_commune.parquet",
        CORE_PROCESSED / "filosofi.parquet",
        CORE_PROCESSED / "qpv_commune.parquet",
    ]
)

from analyses.sante.src.run_queries import get_connection

INSEE_CODE_RE = re.compile(r"^(?:\d{5}|2[AB]\d{3})$")


def test_sql_files_and_figures_exist() -> None:
    sql_files = sorted(SQL_DIR.glob("*.sql"))
    assert len(sql_files) == 5
    for name in [
        "01_qa_couverture.sql",
        "02_deciles_apl_2024.sql",
        "03_evolution_et_relevo_65.sql",
        "04_ranking_departemental_pondere.sql",
        "05_apl_pauvrete_qpv.sql",
    ]:
        assert (SQL_DIR / name).is_file()

    for name in [
        "01_apl_total_vs_65_departements.png",
        "02_deciles_apl_2024_distribution.png",
        "03_apl_territoire_qpv_pauvrete.png",
    ]:
        fig = FIG_DIR / name
        assert fig.is_file(), f"Missing figure: {name}"
        assert fig.stat().st_size > 10_000, f"Figure too small: {name}"


@pytest.mark.skipif(not PROCESSED_READY, reason="Processed Parquet files not present locally")
def test_excel_parsing_codes_and_uniqueness() -> None:
    df = pl.read_parquet(PROCESSED_DIR / "apl_mg.parquet")
    assert set(df["millesime"].unique().to_list()) == {2022, 2023, 2024}

    counts = df.group_by("millesime").len()
    for row in counts.to_dicts():
        assert 34_000 <= row["len"] <= 35_500

    assert df.select(["code_commune", "millesime"]).is_unique().all()

    codes = df["code_commune"].to_list()
    assert all(INSEE_CODE_RE.match(c) for c in codes), "Found invalid INSEE code from Excel parsing"
    assert df.filter(pl.col("apl_mg_65_ou_moins") > pl.col("apl_mg") + 1e-6).height == 0


@pytest.mark.skipif(not PROCESSED_READY, reason="Processed Parquet files not present locally")
def test_weighted_departments_and_all_sql_queries() -> None:
    con = get_connection()
    try:
        deps = con.sql((SQL_DIR / "04_ranking_departemental_pondere.sql").read_text(encoding="utf-8")).pl()
        dep_set = set(deps["dep"].to_list())
        assert len(dep_set) == 100  # France hors Mayotte (976)
        assert {"75", "69", "13", "2A", "2B", "973", "974"}.issubset(dep_set)
        assert "976" not in dep_set

        for sql_file in sorted(SQL_DIR.glob("*.sql")):
            rows = con.sql(sql_file.read_text(encoding="utf-8")).fetchall()
            assert len(rows) > 0, f"{sql_file.name} returned 0 rows"
    finally:
        con.close()
