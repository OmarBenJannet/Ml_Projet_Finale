"""
Figures Plotly (JSON) pour le dashboard métier — thème sombre Sougui (or / ambre).
"""
from __future__ import annotations

import json
from typing import Any

import numpy as np
import plotly.graph_objects as go
import plotly.io as pio


def _layout(title: str | None = None) -> dict[str, Any]:
    lo = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(18, 26, 40, 0.92)",
        font=dict(color="#e8e6e3", family="Outfit, Segoe UI, sans-serif", size=13),
        margin=dict(l=52, r=28, t=56, b=52),
        xaxis=dict(
            gridcolor="rgba(251, 191, 36, 0.1)",
            zeroline=False,
            linecolor="rgba(251, 191, 36, 0.2)",
        ),
        yaxis=dict(
            gridcolor="rgba(251, 191, 36, 0.1)",
            zeroline=False,
            linecolor="rgba(251, 191, 36, 0.2)",
        ),
        hovermode="x unified",
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11, color="#b8a88a"),
        ),
    )
    if title:
        lo["title"] = dict(text=title, font=dict(size=16, color="#fcd34d"))
    return lo


def figure_couts_hist_pred(
    periodes: list[str],
    montants_hist: list[float],
    derniere_periode: str,
    montant_pred: float,
) -> dict[str, Any]:
    """Histogramme / barres historique + point ou barre prédiction."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=periodes,
            y=montants_hist,
            name="Historique (TND / mois)",
            marker=dict(color="rgba(56, 189, 248, 0.55)", line=dict(width=0)),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[derniere_periode, "Projection"],
            y=[montants_hist[-1] if montants_hist else 0, montant_pred],
            mode="lines+markers",
            name="Prédiction",
            line=dict(color="#fbbf24", width=3),
            marker=dict(size=12, color="#f59e0b", line=dict(width=2, color="#fff8e7")),
        )
    )
    fig.update_layout(**_layout("Prédiction vs historique mensuel"))
    fig.update_yaxes(title="Montant HT (TND)")
    return json.loads(pio.to_json(fig, validate=False))


def figure_flux_avec_incertitude(
    labels: list[str],
    historique: list[float | None],
    prevision_mediane: list[float | None],
    borne_haute: list[float | None],
    borne_basse: list[float | None],
) -> dict[str, Any]:
    """Série + zone d'ombre (incertitude) sur la partie prévision."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=labels,
            y=historique,
            name="Historique",
            connectgaps=False,
            line=dict(color="#38bdf8", width=2.5),
        )
    )
    if any(p is not None for p in prevision_mediane):
        fig.add_trace(
            go.Scatter(
                x=labels,
                y=borne_haute,
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=labels,
                y=borne_basse,
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(251, 191, 36, 0.18)",
                name="Incertitude (prévision)",
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=labels,
                y=prevision_mediane,
                name="Prévision médiane",
                line=dict(color="#fbbf24", width=2, dash="dash"),
                connectgaps=True,
            )
        )
    fig.update_layout(**_layout("Flux de commandes & trajectoire"))
    fig.update_yaxes(title="Volume mensuel")
    return json.loads(pio.to_json(fig, validate=False))


def figure_segmentation(points: list[dict[str, Any]]) -> dict[str, Any]:
    """Nuage 2D ; le point sélectionné est sur-tracé (clignotement côté client)."""
    xs, ys, cols, texts, sizes = [], [], [], [], []
    sx = sy = None
    for p in points:
        if p.get("highlight"):
            sx, sy = p["x"], p["y"]
            continue
        xs.append(p["x"])
        ys.append(p["y"])
        cols.append(p.get("color") or "#64748b")
        texts.append(f"{p.get('nom', '')}<br>{p.get('segment', '')}")
        sizes.append(9)
    fig = go.Figure()
    if xs:
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="markers",
                name="Fournisseurs",
                marker=dict(size=sizes, color=cols, opacity=0.85, line=dict(width=0)),
                text=texts,
                hovertemplate="%{text}<extra></extra>",
            )
        )
    if sx is not None:
        fig.add_trace(
            go.Scatter(
                x=[sx],
                y=[sy],
                mode="markers",
                name="Votre sélection",
                marker=dict(
                    size=22,
                    color="#fbbf24",
                    line=dict(width=3, color="#fffbeb"),
                    opacity=1,
                ),
                hovertemplate="Fournisseur sélectionné<extra></extra>",
            )
        )
    fig.update_layout(**_layout("Segmentation (PCA)"))
    fig.update_xaxes(title="Axe 1")
    fig.update_yaxes(title="Axe 2")
    return json.loads(pio.to_json(fig, validate=False))


def evaluer_risque_rupture(valeurs: list[float], prevision: list[float]) -> dict[str, Any]:
    """Heuristique simple : pente historique + niveau prévu vs moyenne."""
    v = [float(x) for x in valeurs if x is not None and x == x]
    if len(v) < 3:
        return {"niveau": "Indéterminé", "detail": "Pas assez d'historique pour estimer un risque."}
    slope = (v[-1] - v[-3]) / 2.0
    mean_v = float(np.mean(v))
    fut_avg = float(np.mean([x for x in prevision if x is not None])) if prevision else mean_v
    rel = (fut_avg - mean_v) / max(mean_v, 1e-6)
    if slope < -0.08 * mean_v and rel < -0.05:
        return {
            "niveau": "Élevé",
            "detail": "La tendance récente est à la baisse et la prévision reste sous la moyenne : risque de tension sur le flux.",
        }
    if slope < 0 or rel < -0.02:
        return {
            "niveau": "Modéré",
            "detail": "Légère dégradation ou plateau : surveiller les stocks et les délais fournisseur.",
        }
    return {
        "niveau": "Maîtrisé",
        "detail": "Le flux reste aligné avec l'historique : priorité standard sur ce point.",
    }
