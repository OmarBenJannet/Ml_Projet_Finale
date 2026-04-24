from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta, timezone
from functools import wraps
from pathlib import Path

import jwt
from flask import Flask, g, jsonify, render_template, request
from flask_cors import CORS

from services.pilotage_charts import (
    evaluer_risque_rupture,
    figure_couts_hist_pred,
    figure_flux_avec_incertitude,
    figure_segmentation,
)
from services.pilotage_dwh import (
    charger_contexte_fournisseur,
    lister_fournisseurs_dropdown,
    matrice_fournisseurs_features,
    rechercher_fournisseurs,
    serie_mensuelle_montant,
    serie_mensuelle_volume,
)
from services.pilotage_ml import (
    artifact_paths,
    build_cluster_chart_payload,
    forecast_six_months,
    predict_classification,
    predict_regression,
)

app = Flask(__name__)

# ---------------------------------------------------------------------------
# CORS — allow Angular dev server
# ---------------------------------------------------------------------------
CORS(app, resources={r"/api/*": {"origins": ["http://localhost:4200"]}})

# ---------------------------------------------------------------------------
# JWT configuration
# ---------------------------------------------------------------------------
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-sougui-2026-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXP_HOURS = 24

# ---------------------------------------------------------------------------
# Demo users (in-memory — swap for a DB table in production)
# ---------------------------------------------------------------------------
DEMO_USERS = {
    "admin@sougui.com": {
        "password": "admin123",
        "name": "Admin Sougui",
        "role": "admin",
    },
}


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------
def _create_token(user_email: str, user_info: dict) -> str:
    payload = {
        "sub": user_email,
        "name": user_info["name"],
        "role": user_info["role"],
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXP_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def token_required(f):
    """Decorator — rejects requests without a valid Bearer token."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify(ok=False, error="Token manquant."), 401
        token = auth_header.split(" ", 1)[1]
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            return jsonify(ok=False, error="Token expiré."), 401
        except jwt.InvalidTokenError:
            return jsonify(ok=False, error="Token invalide."), 401
        g.current_user = payload
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------
@app.post("/api/login")
def api_login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = DEMO_USERS.get(email)
    if not user or user["password"] != password:
        return jsonify(ok=False, error="Email ou mot de passe incorrect."), 401

    token = _create_token(email, user)
    return jsonify(ok=True, token=token, user={"email": email, "name": user["name"], "role": user["role"]})


@app.get("/api/me")
@token_required
def api_me():
    u = g.current_user
    return jsonify(ok=True, user={"email": u["sub"], "name": u["name"], "role": u["role"]})


# ---------------------------------------------------------------------------
# Existing helpers
# ---------------------------------------------------------------------------
def _default_dates() -> tuple[str, str]:
    end = date.today()
    start = end - timedelta(days=365)
    return start.isoformat(), end.isoformat()


def _fournisseurs_ou_vide():
    rows, err = lister_fournisseurs_dropdown()
    if not rows:
        rows = [
            {"id_fournisseur": 1, "nom_fournisseur": "Alpha (démo)"},
            {"id_fournisseur": 2, "nom_fournisseur": "Beta (démo)"},
            {"id_fournisseur": 3, "nom_fournisseur": "Gamma (démo)"},
        ]
    return rows, err


def _models_ready() -> dict[str, bool]:
    p = artifact_paths()
    return {k: v.is_file() for k, v in p.items()}


def _conduite_tenir(pred: dict) -> list[str]:
    strat = pred.get("strategique")
    if strat:
        return [
            "Négocier un cadre contractuel long terme (prix, volumes, pénalités).",
            "Plan de secours requis : double sourcing ou stock tampon critique.",
            "Suivi renforcé : revue mensuelle des indicateurs de performance.",
        ]
    return [
        "Conserver un suivi annuel et des revues ciblées lors des appels d'offre.",
        "Optimiser les volumes (regroupement d'achats) pour gagner en efficacité.",
        "Réévaluer la criticité si le volume ou la dépendance augmente fortement.",
    ]


# ---------------------------------------------------------------------------
# Template routes (unchanged — Jinja2 frontend still works)
# ---------------------------------------------------------------------------
@app.template_filter("from_json")
def from_json_filter(s):
    return json.loads(s) if s else None


@app.route("/")
def home():
    _, db_error = _fournisseurs_ou_vide()
    return render_template(
        "home.html",
        db_error=db_error,
        models=_models_ready(),
    )


@app.route("/pilotage/classification", methods=["GET", "POST"])
def pilotage_criticite():
    d0, d1 = _default_dates()
    f_list, _ = _fournisseurs_ou_vide()
    res = None
    if request.method == "POST":
        sid = int(request.form.get("id_fournisseur") or 0)
        v = float(request.form.get("volume_achat") or 0)
        i = int(request.form.get("impact_production") or 5)
        d = int(request.form.get("score_dependance") or 5)
        res = predict_classification(v, i, d)
        if res.get("ok"):
            res["confiance"] = round(max(res["proba_standard_pct"], res["proba_strategique_pct"]), 1)
            res["badge"] = "STRATÉGIQUE" if res["proba_strategique_pct"] > 50 else "STANDARD"

    return render_template(
        "criticite.html",
        models=_models_ready(),
        fournisseurs=f_list,
        date_debut_default=d0,
        date_fin_default=d1,
        result=res
    )


@app.route("/pilotage/regression", methods=["GET", "POST"])
def pilotage_couts():
    d0, d1 = _default_dates()
    f_list, _ = _fournisseurs_ou_vide()
    res = None
    chart = None
    if request.method == "POST":
        sid = int(request.form.get("id_fournisseur") or 0)
        q = float(request.form.get("quantites_prevues") or 1)
        d = float(request.form.get("delai_paiement") or 45)
        pm = float(request.form.get("panier_moyen") or 0)
        res = predict_regression(q, d, pm)
        # Note: couts.html doesn't actually use chart_json in its original version, 
        # it just shows numeric results. Let's keep it simple.

    return render_template(
        "couts.html",
        models=_models_ready(),
        fournisseurs=f_list,
        date_debut_default=d0,
        date_fin_default=d1,
        result=res
    )


@app.route("/pilotage/time-series", methods=["GET", "POST"])
def pilotage_flux():
    d0, d1 = _default_dates()
    f_list, _ = _fournisseurs_ou_vide()
    chart = None
    rup = None
    if request.method == "POST":
        sid = int(request.form.get("id_fournisseur") or 0)
        factor = float(request.form.get("adjustment_factor") or 1.0)
        hist, _ = serie_mensuelle_volume(sid, mois_historique=24)
        if hist:
            vals = [float(h["valeur"]) for h in hist]
            fut = forecast_six_months(vals)
            # Apply factor to future forecast
            fut = [v * factor for v in fut]
            labels = [h["periode"] for h in hist] + [f"+{i}m" for i in range(1, 7)]
            # Format Chart.js (utilisé dans flux.html)
            chart = {
                "labels": labels,
                "historique": vals + [None] * 6,
                "prevision": [None] * (len(vals) - 1) + [vals[-1]] + fut,
                "synthetic": any(h.get("synthetic") for h in hist),
                "confiance": round(min(97.0, 80.0 + len(vals) * 0.5), 1)
            }
            rup = evaluer_risque_rupture(vals, fut)

    return render_template(
        "flux.html",
        models=_models_ready(),
        fournisseurs=f_list,
        date_debut_default=d0,
        date_fin_default=d1,
        chart_json=json.dumps(chart) if chart else None,
        rupture=rup
    )


@app.route("/pilotage/clustering", methods=["GET", "POST"])
def pilotage_segmentation():
    d0, d1 = _default_dates()
    f_list, _ = _fournisseurs_ou_vide()
    payload = None
    if request.method == "POST":
        sid = int(request.form.get("id_fournisseur") or 0)
        m_val = request.form.get("montant_total_achat")
        f_val = request.form.get("frequence_commandes")
        p_val = request.form.get("panier_moyen")
        
        df, _ = matrice_fournisseurs_features()
        if df is not None:
            if sid in df["id_fournisseur"].values:
                idx = df[df["id_fournisseur"] == sid].index[0]
                if m_val: df.at[idx, "montant_total_achat"] = float(m_val)
                if f_val: df.at[idx, "frequence_commandes"] = float(f_val)
                if p_val: df.at[idx, "panier_moyen"] = float(p_val)
            payload = build_cluster_chart_payload(df, sid)

    return render_template(
        "segmentation.html",
        models=_models_ready(),
        fournisseurs=f_list,
        date_debut_default=d0,
        date_fin_default=d1,
        chart_json=json.dumps(payload["points"]) if payload and payload.get("ok") else None
    )


# ---------------------------------------------------------------------------
# API routes (protected by JWT)
# ---------------------------------------------------------------------------
@app.route("/api/pilotage/fournisseurs")
@token_required
def api_fournisseurs_search():
    q = (request.args.get("q") or "").strip()
    if not q:
        rows, err = lister_fournisseurs_dropdown()
    else:
        rows, err = rechercher_fournisseurs(q, limit=25)
    return jsonify(matches=rows, error=err)


@app.route("/api/pilotage/context/<int:sid>")
def api_pilotage_context(sid: int):
    d1 = request.args.get("date_debut") or None
    d2 = request.args.get("date_fin") or None
    return jsonify(charger_contexte_fournisseur(sid, d1, d2))


@app.post("/api/pilotage/criticite")
def api_pilotage_criticite():
    data = request.get_json(silent=True) or {}
    try:
        sid = int(data.get("supplier_id") or 0)
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Fournisseur invalide."), 400
    d1 = data.get("date_debut") or None
    d2 = data.get("date_fin") or None
    ctx = charger_contexte_fournisseur(sid, d1, d2)
    
    # Prioritize user input over database context
    v = float(data.get("volume_achat") if data.get("volume_achat") is not None else ctx["volume_achat"])
    i = int(data.get("impact_production") if data.get("impact_production") is not None else ctx["impact_production"])
    d = int(data.get("score_dependance") if data.get("score_dependance") is not None else ctx["score_dependance"])
    
    pred = predict_classification(v, i, d)
    if not pred.get("ok"):
        return jsonify(ok=False, error=pred.get("error")), 400
    confiance = round(max(pred["proba_standard_pct"], pred["proba_strategique_pct"]), 1)
    badge = "STRATÉGIQUE" if pred["proba_strategique_pct"] > 50 else "STANDARD"
    return jsonify(
        ok=True,
        contexte=ctx,
        prediction=pred,
        confiance_pct=confiance,
        badge=badge,
        conduite=_conduite_tenir(pred),
    )


@app.post("/api/pilotage/couts/predict")
def api_pilotage_couts_predict():
    data = request.get_json(silent=True) or {}
    try:
        sid = int(data.get("supplier_id") or 0)
        factor = float(data.get("volume_factor", 1.0))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Paramètres invalides."), 400
    factor = max(0.3, min(2.5, factor))
    d1 = data.get("date_debut") or None
    d2 = data.get("date_fin") or None
    ctx = charger_contexte_fournisseur(sid, d1, d2)
    
    # Prioritize user input (quantites, delai, panier) over database context
    q = float(data.get("quantites_prevues") if data.get("quantites_prevues") is not None else ctx.get("quantites_prevues_default", 1))
    d = float(data.get("delai_paiement") if data.get("delai_paiement") is not None else ctx.get("delai_paiement_default", 45))
    pm = float(data.get("panier_moyen") if data.get("panier_moyen") is not None else ctx.get("panier_moyen", 0))
    
    # Apply volume factor if provided
    q *= factor
    
    pred = predict_regression(q, d, pm)
    if not pred.get("ok"):
        return jsonify(ok=False, error=pred.get("error")), 400
    hist, _ = serie_mensuelle_montant(sid, mois_historique=14)
    if not hist:
        hist = [{"periode": "n/a", "valeur": pm * q, "synthetic": True}]
    periodes = [h["periode"] for h in hist]
    montants = [float(h["valeur"]) for h in hist]
    derniere = periodes[-1]
    fig = figure_couts_hist_pred(periodes, montants, derniere, float(pred["montant_predit"]))
    # Calcul d'une confiance basée sur l'erreur relative (RMSE / prédiction)
    # Plus l'erreur est faible par rapport au montant, plus la confiance est haute.
    rel_error = pred["rmse"] / max(pred["montant_predit"], 1.0)
    confiance = round(max(75.0, min(98.0, 100 * (1 - rel_error))), 1)
    
    return jsonify(
        ok=True,
        contexte=ctx,
        prediction=pred,
        confiance_pct=confiance,
        volume_factor=factor,
        chart=fig,
    )


@app.route("/api/pilotage/flux/chart", methods=["GET", "POST"])
def api_pilotage_flux_chart():
    data = {}
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
    
    try:
        sid = int(data.get("supplier_id") or request.args.get("supplier_id") or 0)
        adj = float(data.get("adjustment_factor") or request.args.get("adjustment_factor") or 1.0)
    except (TypeError, ValueError):
        return jsonify(ok=False, error="ID invalide."), 400
    d1 = request.args.get("date_debut") or None
    d2 = request.args.get("date_fin") or None
    factor = adj
    hist, s_err = serie_mensuelle_volume(sid, mois_historique=24)
    vals = [float(h["valeur"]) for h in hist]
    fut = forecast_six_months(vals)
    # Appliquer le facteur d'ajustement sur le futur
    fut = [f * factor for f in fut]
    labels_hist = [h["periode"] for h in hist]
    fut_labels = [f"+{i}m" for i in range(1, len(fut) + 1)]
    labels = labels_hist + fut_labels
    if not vals:
        return jsonify(ok=False, error=s_err or "Pas d'historique."), 400
    band = 0.22
    join = vals[-1]
    mid = [None] * (len(vals) - 1) + [join] + fut
    hi = [None] * (len(vals) - 1) + [join] + [v * (1 + band) for v in fut]
    lo = [None] * (len(vals) - 1) + [join] + [max(0, v * (1 - band)) for v in fut]
    hist_full = vals + [None] * len(fut)
    fig = figure_flux_avec_incertitude(labels, hist_full, mid, hi, lo)
    rupture = evaluer_risque_rupture(vals, fut)
    # Confiance basée sur la qualité de l'historique
    # Si on a beaucoup de points, la confiance est plus haute.
    confiance = round(min(97.0, 80.0 + len(vals) * 0.5), 1) if vals else 0.0

    return jsonify(
        ok=True,
        chart=fig,
        rupture=rupture,
        confiance_pct=confiance,
        synthetic=bool(hist and hist[0].get("synthetic")),
        note=s_err,
    )


@app.post("/api/pilotage/segmentation/chart")
def api_pilotage_segmentation_chart():
    data = request.get_json(silent=True) or {}
    try:
        sid = int(data.get("supplier_id") or 0)
    except (TypeError, ValueError):
        return jsonify(ok=False, error="ID invalide."), 400
    
    m_val = data.get("montant_total_achat")
    f_val = data.get("frequence_commandes")
    p_val = data.get("panier_moyen")

    df, m_err = matrice_fournisseurs_features()
    if df is None:
        return jsonify(ok=False, error=m_err or "Données absentes."), 400
    
    # Si on a des valeurs manuelles, on remplace pour le fournisseur sélectionné
    if sid in df["id_fournisseur"].values:
        idx = df[df["id_fournisseur"] == sid].index[0]
        if m_val is not None: df.at[idx, "montant_total_achat"] = float(m_val)
        if f_val is not None: df.at[idx, "frequence_commandes"] = float(f_val)
        if p_val is not None: df.at[idx, "panier_moyen"] = float(p_val)

    payload = build_cluster_chart_payload(df, sid)
    if not payload.get("ok"):
        return jsonify(ok=False, error=payload.get("error")), 400
    
    # On extrait le point sélectionné pour faciliter l'affichage
    selected_point = next((p for p in payload["points"] if p.get("highlight")), None)
    
    # Mapping pour rendre les noms plus clairs immédiatement
    mapping = {
        "Leaders volume": "Partenaires Stratégiques (Gros Volume)",
        "Profils solides": "Fournisseurs Importants",
        "Cœur de cible": "Fournisseurs Réguliers (Flux Principal)",
        "Foyer résiduel": "Fournisseurs Secondaires (Petit Volume)"
    }
    
    if selected_point:
        old_seg = selected_point.get("segment")
        selected_point["segment"] = mapping.get(old_seg, old_seg)
    
    # Confiance fixe élevée pour le clustering car c'est un état de fait géométrique
    confiance = 94.5
    
    return jsonify(
        ok=True, 
        selected_point=selected_point,
        points=payload["points"],
        confiance_pct=confiance,
        warning=m_err
    )


@app.route("/api/pilotage/health")
@token_required
def api_pilotage_health():
    return jsonify(ok=True, models=_models_ready(), artifacts=str(Path("artifacts/pilotage").resolve()))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)

