"""Tests for the per-department commune JSON exporter."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.export_communes import (
    CORE_PROCESSED,
    EDU_PROCESSED,
    SANTE_PROCESSED,
    SEC_PROCESSED,
    export_communes,
)

ALL_PROCESSED_READY = all(
    p.exists()
    for p in [
        CORE_PROCESSED / "cog_commune.parquet",
        CORE_PROCESSED / "filosofi.parquet",
        CORE_PROCESSED / "qpv_commune.parquet",
        EDU_PROCESSED / "ips_colleges.parquet",
        EDU_PROCESSED / "ivac.parquet",
        SANTE_PROCESSED / "apl_mg.parquet",
        SEC_PROCESSED / "ssmsi_com.parquet",
    ]
)


@pytest.mark.skipif(not ALL_PROCESSED_READY, reason="Processed Parquet files not present locally")
def test_export_communes_outputs_and_secrecy_guards(tmp_path: Path) -> None:
    meta = export_communes(tmp_path)
    assert meta["total_communes"] >= 34_800
    assert meta["total_departments"] == 101

    assert (tmp_path / "meta.json").is_file()
    assert (tmp_path / "search_index.json").is_file()
    for dep in ("75", "2A", "973", "976"):
        assert (tmp_path / "deps" / f"{dep}.json").is_file()

    search_index = json.loads((tmp_path / "search_index.json").read_text(encoding="utf-8"))
    assert len(search_index) == meta["total_communes"]

    # Paris 5e has all 4 pillars
    p75 = json.loads((tmp_path / "deps" / "75.json").read_text(encoding="utf-8"))
    p75105 = p75["75105"]
    assert p75105["territoire"]["niveau_vie_median"] == 35960.0
    assert p75105["education"] is not None and p75105["education"]["n_colleges"] >= 5
    assert p75105["sante"] is not None and p75105["sante"]["apl_2024"] > 0
    assert p75105["securite"] is not None and len(p75105["securite"]["indicateurs"]) > 0
    for ind in p75105["securite"]["indicateurs"]:
        if ind["nom"] == "Cambriolages de logement":
            assert ind["denominateur"] == "1 000 logements"
        else:
            assert ind["denominateur"] == "1 000 hab."

    # Mayotte (976) is outside DREES APL and Filosofi 2021 scope
    p976 = json.loads((tmp_path / "deps" / "976.json").read_text(encoding="utf-8"))
    first_976 = next(iter(p976.values()))
    assert first_976["sante"] is None
    assert first_976["territoire"]["taux_pauvrete_60"] is None

    # Statistical secrecy guard: when filosofi_secret=True, at least one Filosofi metric is suppressed (NULL)
    p01 = json.loads((tmp_path / "deps" / "01.json").read_text(encoding="utf-8"))
    for com_data in p01.values():
        if com_data["territoire"]["filosofi_secret"]:
            assert (
                com_data["territoire"]["taux_pauvrete_60"] is None
                or com_data["territoire"]["niveau_vie_median"] is None
            )
