"""
model_builder.py
------------------
Backend logic for the Interactive "Build Your Model" feature. Loads
webapp/data/model_snapshot.json once at import time (cached in memory —
not re-read per request), then fits whatever column combination a user
submits via /api/build-model.

Design rules baked in (see PROMPT_NOTES.md for why):
  - Leakage columns were already excluded when the snapshot was built —
    they're not even present as options.
  - Collinear-pair columns are present but flagged 'disabled' in the
    snapshot metadata; the frontend is responsible for not sending them,
    but this module double-checks and silently ignores them anyway,
    since a client-side bug shouldn't be able to break the fit.
  - VIF > 10 is auto-dropped AFTER fitting the user's selection — not
    before — because which columns are collinear depends on exactly
    which combination was picked. Course-type dummies are exempt,
    matching the published model.
  - All generated language ("thesis question") uses correlational
    wording ("is associated with"), never causal wording ("causes",
    "affects") — this is observational data, not an experiment.
"""

from pathlib import Path
import json
import pandas as pd
import numpy as np
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor

SNAPSHOT_PATH = Path(__file__).parent / "data" / "model_snapshot.json"
PUBLISHED_RESULTS_PATH = Path(__file__).parent / "data" / "regression_results.json"

_snapshot = None
_df = None
_column_lookup = None


def _load():
    global _snapshot, _df, _column_lookup
    if _snapshot is not None:
        return
    with open(SNAPSHOT_PATH) as f:
        _snapshot = json.load(f)
    _df = pd.DataFrame(_snapshot["records"])
    _column_lookup = {c["name"]: c for c in _snapshot["columns"]}


def get_snapshot_metadata():
    _load()
    return {
        "columns": _snapshot["columns"],
        "dependent_variable": _snapshot["dependent_variable"],
        "n_observations": len(_df),
    }


def _disabled_columns():
    return {c["name"] for c in _snapshot["columns"] if c["disabled"]}


def _describe(col):
    meta = _column_lookup.get(col)
    return meta["description"] if meta else col


def _generate_thesis_question(selected, interaction):
    if interaction:
        a, b = interaction
        return {
            "question": f"Does {_describe(a)} change how {_describe(b)} is associated with international postgraduate enrolment?",
            "hypothesis": f"H\u2081: The strength of the association between {_describe(b)} and international postgraduate enrolment differs depending on {_describe(a)}.",
        }
    if len(selected) == 1:
        desc = _describe(selected[0])
        desc_capped = desc[0].upper() + desc[1:] if desc else desc
        return {
            "question": f"What is the relationship between {desc} and international postgraduate enrolment?",
            "hypothesis": f"H\u2081: {desc_capped} is associated with international postgraduate enrolment.",
        }
    if len(selected) > 1:
        cats = []
        for col in selected:
            meta = _column_lookup.get(col)
            if meta and meta["category"] not in cats:
                cats.append(meta["category"])
        if len(cats) == 1:
            cat_text = cats[0]
        elif len(cats) == 2:
            cat_text = f"{cats[0]} and {cats[1]}"
        else:
            cat_text = ", ".join(cats[:-1]) + f", and {cats[-1]}"
        return {
            "question": f"Which combination of {cat_text} factors is most strongly associated with international postgraduate enrolment?",
            "hypothesis": f"H\u2081: {', '.join(_describe(c) for c in selected)} are jointly associated with international postgraduate enrolment.",
        }
    return {"question": None, "hypothesis": None}


def fit_custom_model(selected_columns, interaction=None):
    """
    selected_columns: list of column names the user enabled
    interaction: optional [colA, colB] pair -> adds colA * colB as a term
    """
    _load()

    disabled = _disabled_columns()
    clean_selected = [c for c in selected_columns if c in _df.columns and c not in disabled]

    if len(clean_selected) == 0:
        return {"error": "no_columns", "message": "Select at least one predictor to fit a model."}

    X = _df[clean_selected].copy()
    interaction_label = None
    if interaction and len(interaction) == 2:
        a, b = interaction
        if a in _df.columns and b in _df.columns and a not in disabled and b not in disabled:
            interaction_label = f"{a} × {b}"
            X[interaction_label] = _df[a] * _df[b]
            if a not in clean_selected:
                X[a] = _df[a]
            if b not in clean_selected:
                X[b] = _df[b]

    y = _df[_snapshot["dependent_variable"]]
    y_sqrt = np.sqrt(y.clip(lower=0))

    course_dummies = set(_snapshot["course_type_dummies"])

    # ── VIF pass — auto-drop anything over 10, except course dummies ──
    dropped_for_vif = []
    X_vif_check = X.copy()
    while True:
        if X_vif_check.shape[1] < 2:
            break
        X_const = sm.add_constant(X_vif_check)
        vifs = pd.Series(
            [variance_inflation_factor(X_const.values, i) for i in range(X_const.shape[1])],
            index=X_const.columns,
        )
        vifs = vifs.drop("const", errors="ignore")
        candidates = vifs[(vifs > 10) & (~vifs.index.isin(course_dummies))]
        if candidates.empty:
            break
        worst = candidates.idxmax()
        dropped_for_vif.append(worst)
        X_vif_check = X_vif_check.drop(columns=[worst])

    X_final_cols = X_vif_check.columns.tolist()
    if len(X_final_cols) == 0:
        return {"error": "all_dropped",
                "message": "Every selected predictor was too collinear with the others to fit. Try a different combination."}

    X_final = sm.add_constant(X_vif_check)

    try:
        model = sm.OLS(y_sqrt, X_final).fit(cov_type="HC3")
    except Exception as e:
        return {"error": "fit_failed", "message": str(e)}

    coef_table = pd.DataFrame({
        "predictor": model.params.index,
        "coefficient": model.params.values,
        "std_err": model.bse.values,
        "p_value": model.pvalues.values,
    })
    coef_table = coef_table[coef_table["predictor"] != "const"]

    result = {
        "selected_columns": clean_selected,
        "interaction": interaction_label,
        "dropped_for_vif": dropped_for_vif,
        "diagnostics": {
            "r_squared": float(model.rsquared),
            "adj_r_squared": float(model.rsquared_adj),
            "aic": float(model.aic),
            "n_observations": int(model.nobs),
            "n_predictors": len(X_final_cols),
        },
        "coefficients": coef_table.to_dict(orient="records"),
        "thesis": _generate_thesis_question(clean_selected, [a, b] if interaction_label else None),
    }

    # ── Delta vs. published model, if available ──
    if PUBLISHED_RESULTS_PATH.exists():
        with open(PUBLISHED_RESULTS_PATH) as f:
            published = json.load(f)
        pub_r2 = published.get("diagnostics", {}).get("r_squared")
        pub_aic = published.get("diagnostics", {}).get("aic")
        if pub_r2 is not None:
            result["delta_vs_published"] = {
                "r_squared_delta": round(result["diagnostics"]["r_squared"] - pub_r2, 4),
                "aic_delta": round(result["diagnostics"]["aic"] - pub_aic, 1) if pub_aic else None,
                "published_r_squared": pub_r2,
            }

    return result
