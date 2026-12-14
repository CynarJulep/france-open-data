"""Generate publication-grade figures for the DEPP IPS & IVAC analysis."""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import polars as pl

ANALYSIS_DIR = Path(__file__).resolve().parents[1]
if str(ANALYSIS_DIR / "src") not in sys.path:
    sys.path.insert(0, str(ANALYSIS_DIR / "src"))

from run_queries import get_connection  # noqa: E402

FIG_DIR = ANALYSIS_DIR / "outputs" / "figures"
SQL_DIR = ANALYSIS_DIR / "sql"

PAPER = "#faf9f5"
INK = "#202c32"
MUTED = "#626965"
LINE = "#d4d7cf"
PUBLIC_COLOR = "#365c45"
PRIVE_COLOR = "#b85d3b"


def _setup_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": PAPER,
            "axes.facecolor": PAPER,
            "axes.edgecolor": LINE,
            "axes.labelcolor": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": INK,
            "font.family": "DejaVu Sans",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def make_fig_ips_vs_va(con) -> Path:
    """Figure 1: Scatter of IPS (2024-2025) vs DNB Value Added (2025) by sector."""
    df = con.sql(
        """
        SELECT i.ips, i.secteur, v.va_taux_reussite_g
        FROM ips_colleges i
        JOIN ivac v ON i.uai = v.uai
        WHERE i.annee_scolaire = '2024-2025'
          AND v.session = 2025
          AND i.ips IS NOT NULL
          AND v.va_taux_reussite_g IS NOT NULL
        """
    ).pl()

    pub = df.filter(pl.col("secteur") == "public")
    priv = df.filter(pl.col("secteur") != "public")

    fig, ax = plt.subplots(figsize=(9.5, 5.8), dpi=180)
    ax.axhline(0, color=INK, linewidth=1.0, linestyle="--", alpha=0.6, zorder=1)
    ax.scatter(
        pub["ips"],
        pub["va_taux_reussite_g"],
        s=11,
        alpha=0.28,
        color=PUBLIC_COLOR,
        edgecolors="none",
        label=f"Public (n = {len(pub):,})".replace(",", " "),
        zorder=2,
    )
    ax.scatter(
        priv["ips"],
        priv["va_taux_reussite_g"],
        s=12,
        alpha=0.35,
        color=PRIVE_COLOR,
        edgecolors="none",
        label=f"Privé sous contrat (n = {len(priv):,})".replace(",", " "),
        zorder=3,
    )

    ax.set_xlabel("Indice de position sociale (IPS, rentrée 2024–2025)", fontsize=10, labelpad=8)
    ax.set_ylabel("Valeur ajoutée du taux de réussite au DNB (pts, session 2025)", fontsize=10, labelpad=8)
    ax.set_xlim(50, 168)
    ax.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.6)

    fig.suptitle(
        "IPS et valeur ajoutée au DNB : forte dispersion, sans déterminisme linéaire",
        fontsize=12.5,
        fontweight="bold",
        x=0.125,
        ha="left",
        y=0.96,
    )
    fig.text(
        0.125,
        0.915,
        "Lecture descriptive par établissement (collèges appariés par UAI, n = 6 202 ; corrélation ≠ causalité).",
        fontsize=9,
        color=MUTED,
    )
    ax.legend(frameon=False, loc="upper right", fontsize=9, markerscale=1.8)
    fig.text(
        0.125,
        0.015,
        "Source : DEPP (IPS collèges 2024–2025, IVAC session 2025) · Licence Ouverte v2.0",
        fontsize=8,
        color=MUTED,
    )

    out = FIG_DIR / "01_ips_vs_va_dnb.png"
    fig.tight_layout(rect=(0, 0.04, 1, 0.89))
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def make_fig_gap_academies(con) -> Path:
    """Figure 2: Dumbbell chart of mean IPS Public vs Privé across academies."""
    sql = (SQL_DIR / "03_gap_public_prive.sql").read_text(encoding="utf-8")
    df = con.sql(sql).pl().sort("gap_prive_minus_public", descending=False)

    academies = df["academie"].to_list()
    pub_means = df["ips_mean_public"].to_list()
    priv_means = df["ips_mean_prive"].to_list()
    gaps = df["gap_prive_minus_public"].to_list()
    y = list(range(len(academies)))

    fig, ax = plt.subplots(figsize=(9.5, 8.8), dpi=180)
    for yi, p0, p1 in zip(y, pub_means, priv_means):
        ax.plot([p0, p1], [yi, yi], color=LINE, linewidth=2.0, zorder=1)

    ax.scatter(pub_means, y, color=PUBLIC_COLOR, s=48, label="Public", zorder=3)
    ax.scatter(priv_means, y, color=PRIVE_COLOR, s=48, label="Privé sous contrat", zorder=3)

    for yi, p1, gap in zip(y, priv_means, gaps):
        ax.text(p1 + 1.2, yi, f"+{gap:.1f}", va="center", fontsize=7.8, color=MUTED)

    ax.set_yticks(y)
    ax.set_yticklabels(academies, fontsize=8.3)
    ax.set_xlabel("IPS moyen (rentrée 2024–2025)", fontsize=10, labelpad=8)
    ax.set_xlim(70, 156)
    ax.grid(axis="x", color=LINE, linewidth=0.6, alpha=0.6)

    fig.suptitle(
        "Écart d'IPS moyen entre secteur public et privé sous contrat par académie",
        fontsize=12.5,
        fontweight="bold",
        x=0.125,
        ha="left",
        y=0.97,
    )
    fig.text(
        0.125,
        0.935,
        "Rentrée 2024–2025 · Académies triées par écart décroissant (moyenne des écarts : +21,3 pts).",
        fontsize=9,
        color=MUTED,
    )
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    fig.text(
        0.125,
        0.01,
        "Source : DEPP (IPS collèges 2024–2025) · Licence Ouverte v2.0 · Note : ne pas surinterpréter ≤ 3 pts.",
        fontsize=8,
        color=MUTED,
    )

    out = FIG_DIR / "02_gap_public_prive_academies.png"
    fig.tight_layout(rect=(0, 0.03, 1, 0.92))
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def make_fig_territoire(con) -> Path:
    """Figure 3: Two-panel territorial view (QPV concentration in D1 + poverty vs IPS)."""
    qpv_df = con.sql((SQL_DIR / "07_concentration_decile_inferieur.sql").read_text(encoding="utf-8")).pl()
    com_df = con.sql(
        """
        SELECT
            i.code_commune,
            AVG(i.ips) AS ips_mean_com,
            fp.obs_value AS taux_pauvrete_60
        FROM ips_colleges i
        JOIN filosofi fp
          ON fp.geo = i.code_commune
         AND fp.geo_object = 'COM'
         AND fp.filosofi_measure = 'PR_MD60'
         AND fp.conf_status = 'F'
        WHERE i.annee_scolaire = '2024-2025'
          AND i.ips IS NOT NULL
          AND fp.obs_value IS NOT NULL
        GROUP BY i.code_commune, fp.obs_value
        """
    ).pl()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5.2), dpi=180, gridspec_kw={"width_ratios": [1, 1.35]})

    labels = ["Commune sans QPV\n(n = 4 165)", "Commune avec QPV\n(n = 2 821)"]
    pcts = qpv_df.sort("flag_qpv")["pct_in_d1"].to_list()
    bars = ax1.bar(labels, pcts, color=[PUBLIC_COLOR, PRIVE_COLOR], width=0.52)
    for bar, val in zip(bars, pcts):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            val + 0.7,
            f"{val:.1f} %",
            ha="center",
            fontsize=10,
            fontweight="bold",
            color=INK,
        )
    ax1.set_ylim(0, 27)
    ax1.set_ylabel("Part des collèges dans le 1er décile IPS (%)", fontsize=9.5)
    ax1.set_title("Concentration dans le décile IPS le plus bas (D1)", fontsize=10.5, fontweight="bold", pad=10)
    ax1.grid(axis="y", color=LINE, linewidth=0.6, alpha=0.6)

    ax2.scatter(
        com_df["taux_pauvrete_60"],
        com_df["ips_mean_com"],
        s=10,
        alpha=0.28,
        color=PUBLIC_COLOR,
        edgecolors="none",
    )
    ax2.set_xlabel("Taux de pauvreté communal à 60 % (%, Filosofi 2021)", fontsize=9.5)
    ax2.set_ylabel("IPS moyen des collèges de la commune", fontsize=9.5)
    ax2.set_title(
        f"Pauvreté communale et IPS moyen ({len(com_df):,} communes)".replace(",", " "),
        fontsize=10.5,
        fontweight="bold",
        pad=10,
    )
    ax2.grid(color=LINE, linewidth=0.6, alpha=0.6)

    fig.suptitle(
        "Inscription territoriale de l'IPS : quartiers prioritaires (QPV) et pauvreté communale",
        fontsize=12.5,
        fontweight="bold",
        x=0.06,
        ha="left",
        y=0.97,
    )
    fig.text(
        0.06,
        0.015,
        "Sources : DEPP (IPS 2024–2025), ANCT (QPV 2024), INSEE (Filosofi 2021, CONF_STATUS='F', hors Guadeloupe/Guyane/Mayotte).",
        fontsize=8,
        color=MUTED,
    )

    out = FIG_DIR / "03_ips_territoire_qpv_pauvrete.png"
    fig.tight_layout(rect=(0.02, 0.045, 0.99, 0.92))
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def main() -> None:
    """Generate all education analysis figures."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _setup_style()
    con = get_connection()
    try:
        paths = [
            make_fig_ips_vs_va(con),
            make_fig_gap_academies(con),
            make_fig_territoire(con),
        ]
    finally:
        con.close()
    for path in paths:
        print(f"Generated {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
