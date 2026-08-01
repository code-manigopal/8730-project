"""
app.py
------
Local Flask dashboard for the PG International Enrolment regression project.

Reads webapp/data/regression_results.json (written by
05_merge_and_regress.py) and serves:
    /               dashboard: diagnostics, significant/non-significant
                    predictors, residual & fit charts
    /architecture   pipeline flow: Raw Data -> 3 stores -> merge -> model
    /build-model    interactive column-picker: pick predictors/interactions,
                    fit a model live, see results vs. the published one
    /api/build-model  POST: fits a custom model from selected columns
    /api/results    raw JSON (dashboard.js fetches this; also lets you
                    hit "Refresh data" without restarting Flask, as long
                    as you've rerun the pipeline script since)

Run:
    pip install flask --break-system-packages
    python app.py
    -> http://127.0.0.1:5000
"""

import json
import os
from pathlib import Path
from flask import Flask, render_template, jsonify, request
import model_builder

app = Flask(__name__)

DATA_PATH = Path(__file__).parent / "data" / "regression_results.json"


def load_results():
    if not DATA_PATH.exists():
        return None
    with open(DATA_PATH) as f:
        return json.load(f)


@app.route("/")
def dashboard():
    data = load_results()
    return render_template("dashboard.html", data=data)


@app.route("/architecture")
def architecture():
    data = load_results()
    return render_template("architecture.html", data=data)


@app.route("/team")
def team():
    return render_template("team.html")


@app.route("/data-sources")
def data_sources():
    return render_template("data_sources.html")


@app.route("/pre-preparation")
def pre_preparation():
    return render_template("pre_preparation.html")


@app.route("/interaction")
def interaction():
    data = load_results()
    return render_template("interaction.html", data=data)


@app.route("/geography")
def geography():
    data = load_results()
    return render_template("geography.html", data=data)


@app.route("/limitations")
def limitations():
    data = load_results()
    return render_template("limitations.html", data=data)


@app.route("/api/results")
def api_results():
    data = load_results()
    if data is None:
        return jsonify({"error": "no_data",
                         "message": "Run 05_merge_and_regress.py first to generate regression_results.json"}), 404
    return jsonify(data)


@app.route("/build-model")
def build_model_page():
    try:
        metadata = model_builder.get_snapshot_metadata()
    except FileNotFoundError:
        metadata = None

    grouped_columns = []
    if metadata:
        seen = {}
        for col in metadata["columns"]:
            seen.setdefault(col["category"], []).append(col)
        grouped_columns = list(seen.items())

    return render_template("build_model.html", metadata=metadata, grouped_columns=grouped_columns)


@app.route("/api/build-model", methods=["POST"])
def api_build_model():
    body = request.get_json(force=True, silent=True) or {}
    selected = body.get("columns", [])
    interaction = body.get("interaction")  # e.g. ["AACSB_Accredited", "InternationalTuitionFee_CAD"]
    try:
        result = model_builder.fit_custom_model(selected, interaction)
    except FileNotFoundError:
        return jsonify({"error": "no_snapshot",
                         "message": "Run 06_export_model_snapshot.py first to generate model_snapshot.json"}), 404
    status = 400 if "error" in result else 200
    return jsonify(result), status


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)