"""
05_merge_and_regress.py
-------------------------
Reconstructs the Processed_Data dataframe by pulling from all three stores
and joining on UniversityID / CityID, then runs the same OLS regression
logic as the original script (unchanged: sqrt(y), HC3 SEs, VIF filtering,
leakage exclusion, 2025-only city indexes).

This replaces reading Processed_Data from the Excel file — everything
downstream (model_df construction onward) is identical to the original
UniversityCity_..._ProcessingAndRegression.py.

Prereqs:
    pip install mysql-connector-python firebase-admin pymongo pandas ^
        numpy statsmodels python-dotenv openpyxl geonamescache --break-system-packages

    .env must have MYSQL_*, FIREBASE_SERVICE_ACCOUNT_PATH, MONGODB_ATLAS_URI,
    MONGODB_DB_NAME all set (same .env used by the three loaders).

Usage:
    python 05_merge_and_regress.py
"""

from pathlib import Path
import os
import pandas as pd
import numpy as np
import mysql.connector
import firebase_admin
from firebase_admin import credentials, firestore
from pymongo import MongoClient
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────────────────────────────────────
# 1. FETCH — Courses (MySQL)
# ─────────────────────────────────────────────────────────────────────────────

mysql_conn = mysql.connector.connect(
    host=os.environ["MYSQL_HOST"],
    port=int(os.environ["MYSQL_PORT"]),
    user=os.environ["MYSQL_USER"],
    password=os.environ["MYSQL_PASSWORD"],
    database=os.environ["MYSQL_DATABASE"],
)
courses_df = pd.read_sql(
    "SELECT UniversityID, CityID, CourseName, CourseType, "
    "NumberOfIntakes, DurationMonths, InternationalTuitionFeeCAD "
    "FROM Courses",
    mysql_conn,
)
mysql_conn.close()
print(f"Fetched {len(courses_df)} courses from MySQL")

# ─────────────────────────────────────────────────────────────────────────────
# 2. FETCH — Universities (Firestore)
# ─────────────────────────────────────────────────────────────────────────────

cred = credentials.Certificate(os.environ["FIREBASE_SERVICE_ACCOUNT_PATH"])
firebase_admin.initialize_app(cred)
fs_db = firestore.client()

univ_docs = fs_db.collection("Universities").stream()
universities_df = pd.DataFrame([
    {**doc.to_dict(), "UniversityID": doc.id} for doc in univ_docs
])
print(f"Fetched {len(universities_df)} universities from Firestore")

# ─────────────────────────────────────────────────────────────────────────────
# 3. FETCH — Cities (MongoDB)
# ─────────────────────────────────────────────────────────────────────────────

mongo_client = MongoClient(os.environ["MONGODB_ATLAS_URI"])
mongo_db = mongo_client[os.environ["MONGODB_DB_NAME"]]
cities_df = pd.DataFrame(list(mongo_db["Cities"].find({})))
cities_df = cities_df.rename(columns={"_id": "CityID"})
mongo_client.close()
print(f"Fetched {len(cities_df)} cities from MongoDB")

# ─────────────────────────────────────────────────────────────────────────────
# 4. JOIN — Courses -> Universities -> Cities
# ─────────────────────────────────────────────────────────────────────────────

merged = courses_df.merge(universities_df, on="UniversityID", how="left")
merged = merged.merge(cities_df, on="CityID", how="left", suffixes=("", "_city"))

print(f"Merged shape: {merged.shape[0]} rows x {merged.shape[1]} cols")

# ─────────────────────────────────────────────────────────────────────────────
# 5. REBUILD — Processed_Data-equivalent columns
# ─────────────────────────────────────────────────────────────────────────────
# Regenerate the 5 course-type dummy columns from the single CourseType value
# (dummies are a modeling concern, not a storage concern — see Courses schema)

course_type_dummy_map = {
    "Full-Time":         "Full-Time Course",
    "Part-Time":         "Part-Time Course",
    "Distance Learning": "Distance Learning Course",
    "Dual Degree":       "Dual Degree Course",
    "Executive MBA":     "Executive MBA Course",
}
for label, col_name in course_type_dummy_map.items():
    merged[col_name] = (merged["CourseType"] == label).astype(int)

# Rename Firestore/Mongo snake_case fields back to the original
# Processed_Data column names the regression logic expects.
RENAME_BACK = {
    "adjusted_qs_rank":                 "AdjustedQSRank",
    "min_gpa_requirement":              "MinimumGPARequirement",
    "gmat_req_rank":                    "GMAT_Req_Rank",
    "ielts_req_rank":                   "IELTS_Req_Rank",
    "toefl_req_rank":                   "TOEFL_Req_Rank",
    "pte_req_rank":                     "PTE_Req_Rank",
    "duolingo_req_rank":                "Duolingo_Req_Rank",
    "aacsb_accredited":                 "AACSB_Accredited",
    "amba_accredited":                  "AMBA_Accredited",
    "equis_accredited":                 "EQUIS_Accredited",
    "triple_crown":                     "TripleCrown",
    "total_students":                   "TotalStudents",
    "total_ug_students_pct":            "TotalUGStudents%",
    "total_pg_students_pct":            "TotalPGStudents%",
    "total_international_students":     "TotalInternationalStudents",
    "total_pg_international_students":  "TotalPGInternationalStudents",
    "ug_international_students_pct":    "UGInternationalStudents%",
    "pg_international_students_pct":    "PGInternationalStudents%",
    "total_faculty_staff":              "TotalFacultyStaff",
    "domestic_staff_pct":               "DomesticStaff%",
    "international_staff_pct":          "InternationalStaff%",
    "academic_reputation":              "AcademicReputation",
    "citations_per_faculty":            "CitationsPerFaculty",
    "employment_outcomes":              "EmploymentOutcomes",
    "employer_reputation":              "EmployerReputation",
    "faculty_student_ratio":            "FacultyStudentRatio",
    "international_faculty_ratio":      "InternationalFacultyRatio",
    "international_research_network":   "InternationalResearchNetwork",
    "international_student_diversity":  "InternationalStudentDiversity",
    "international_student_ratio":      "InternationalStudentRatio",
    "sustainability":                   "Sustainability",
    "climate_index_2025":               "ClimateIndex2025",
    "crime_rate_index_2025":            "CrimeRateIndex2025",
    "cost_of_living_index_2025":        "CostofLivingIndex2025",
    "rent_index_2025":                  "RentIndex2025",
    "groceries_index_2025":             "GroceriesIndex2025",
    "healthcare_index_2025":            "HealthCareIndex2025",
    "pollution_index_2025":             "PollutionIndex2025",
    "DurationMonths":                   "Duration (Months)",
    "InternationalTuitionFeeCAD":       "InternationalTuitionFee_CAD",
}
merged = merged.rename(columns=RENAME_BACK)

# Mongo returns all 3 years per index; original script keeps 2025 only to
# avoid cross-year multicollinearity — drop 2023/2024 (snake_case suffixes,
# since these weren't touched by RENAME_BACK).
merged = merged.drop(
    columns=[c for c in merged.columns if c.endswith("_2023") or c.endswith("_2024")],
    errors="ignore",
)

model_df = merged.copy()

# ═════════════════════════════════════════════════════════════════════════
# FROM HERE ON: IDENTICAL TO THE ORIGINAL SCRIPT'S MODEL SECTION
# (only city_id/2023/2024 index columns and identifier columns dropped)
# ═════════════════════════════════════════════════════════════════════════

model_df = model_df.drop(
    columns=["UniversityID", "CityID", "CourseName", "CourseType",
             "university_name", "city_id", "country", "city"],
    errors="ignore",
)

y = model_df["TotalPGInternationalStudents"]

leakage = [
    "TotalPGInternationalStudents",
    "TotalInternationalStudents",
    "InternationalStudentRatio",
    "UGInternationalStudents%",
    "PGInternationalStudents%",
]
X = model_df.drop(columns=leakage, errors="ignore")
X = X.drop(columns=["Full-Time Course"], errors="ignore")

X = X.drop(columns=[
    "TotalUGStudents%",
    "DomesticStaff%",
    "GroceriesIndex2025",
], errors="ignore")

combined = pd.concat([y, X], axis=1).dropna(subset=["TotalPGInternationalStudents"])
combined = combined.fillna(combined.median(numeric_only=True))

y_clean = combined["TotalPGInternationalStudents"]
X_clean = combined.drop(columns=["TotalPGInternationalStudents"])
X_clean = X_clean.apply(pd.to_numeric, errors="coerce")

print(f"\nObservations : {len(y_clean)}")
print(f"Predictors   : {X_clean.shape[1]}")

course_dummies = [
    "Part-Time Course", "Distance Learning Course",
    "Dual Degree Course", "Executive MBA Course",
]

X_vif = sm.add_constant(X_clean)
vif_df = pd.DataFrame({
    "Feature": X_vif.columns,
    "VIF": [variance_inflation_factor(X_vif.values, i) for i in range(X_vif.shape[1])]
}).sort_values("VIF", ascending=False)

print(vif_df.to_string(index=False), "\n")

high_vif_cols = [
    c for c in vif_df[vif_df["VIF"] > 10]["Feature"]
    if c != "const" and c not in course_dummies
]
X_clean = X_clean.drop(columns=high_vif_cols, errors="ignore")

y_sqrt = np.sqrt(y_clean)
X_final = sm.add_constant(X_clean)
model = sm.OLS(y_sqrt, X_final).fit(cov_type="HC3")

print(model.summary())

import json
from datetime import datetime, timezone
from geo_utils import get_city_coords
from scipy import stats as scipy_stats

# ─────────────────────────────────────────────────────────────────────────────
# CORE FIT ARTIFACTS — computed once, reused by every section below
# ─────────────────────────────────────────────────────────────────────────────

fitted = model.fittedvalues
residuals = model.resid
predicted_actual_scale = fitted ** 2  # back-transform sqrt(y) -> y

# Q-Q plot data: theoretical normal quantiles vs. ordered residual quantiles,
# plus the reference line's slope/intercept (osl fit) — same as scipy's
# probplot, just returned as raw arrays for the dashboard to draw itself.
(qq_theoretical, qq_sample), (qq_slope, qq_intercept, _) = scipy_stats.probplot(residuals, dist="norm")

coef_table = pd.DataFrame({
    "predictor": model.params.index,
    "coefficient": model.params.values,
    "std_err": model.bse.values,
    "p_value": model.pvalues.values,
    "ci_low": model.conf_int()[0].values,
    "ci_high": model.conf_int()[1].values,
})
coef_table = coef_table[coef_table["predictor"] != "const"]

significant = coef_table[coef_table["p_value"] < 0.05].sort_values(
    "coefficient", key=abs, ascending=False
)
non_significant = coef_table[coef_table["p_value"] >= 0.05].sort_values("p_value")

# ─────────────────────────────────────────────────────────────────────────────
# ROBUSTNESS METRICS — condition number, alongside the VIF/HC3 already computed
# ─────────────────────────────────────────────────────────────────────────────

cond_number = float(np.linalg.cond(X_final.values))

# ─────────────────────────────────────────────────────────────────────────────
# KEY TAKEAWAYS — plain-English phrasing for the top-3 significant predictors
# ─────────────────────────────────────────────────────────────────────────────

TAKEAWAY_PHRASES = {
    "InternationalResearchNetwork": "A stronger international research network is the single biggest draw for international postgraduate students — collaboration visibility outweighs almost every other factor.",
    "AACSB_Accredited": "AACSB accreditation alone is associated with a large jump in international enrolment — it functions as a trust signal international applicants filter on.",
    "MinimumGPARequirement": "Counterintuitively, a higher minimum GPA requirement is associated with MORE international students, not fewer — likely a selectivity/prestige signal rather than a barrier.",
    "TOEFL_Req_Rank": "Higher (stricter) TOEFL requirements are associated with fewer international students — language-test friction measurably costs enrolment.",
    "Duolingo_Req_Rank": "Stricter Duolingo English Test requirements are associated with fewer international students, similar to the TOEFL effect.",
    "PTE_Req_Rank": "Accepting (or requiring) PTE is associated with MORE international students — likely reflects broader test-acceptance flexibility.",
    "InternationalStudentDiversity": "A more diverse existing international student body attracts more international students — a network effect.",
    "TotalPGStudents%": "Universities with a larger postgraduate population overall also draw more international postgraduates.",
    "Sustainability": "Higher sustainability scores are associated with FEWER international students in this dataset — plausibly a proxy for other institutional factors rather than a direct driver.",
    "EmploymentOutcomes": "Stronger graduate employment outcomes are associated with more international enrolment — a clear ROI signal for applicants.",
    "RentIndex2025": "Higher city rent is associated with MORE international students — likely reflects that expensive cities tend to be major, in-demand metros, not a deterrent on its own.",
    "HealthCareIndex2025": "Better city healthcare quality is associated with FEWER international students in this model — likely capturing a different underlying city-type effect rather than healthcare itself deterring students.",
    "PollutionIndex2025": "Higher city pollution is associated with fewer international students, all else equal.",
    "GMAT_Req_Rank": "Requiring a higher GMAT band is associated with MORE international students — another selectivity/prestige signal.",
    "AdjustedQSRank": "A better (lower-numbered) QS rank is associated with more international students, as expected.",
    "Distance Learning Course": "Distance learning courses draw significantly MORE international students than full-time on-campus courses — flexibility matters.",
    "InternationalTuitionFee_CAD": "Higher international tuition is associated with a small but statistically significant drop in enrolment — see the Interaction Analysis section for how this interacts with accreditation.",
}

top3 = significant.head(3)
key_takeaways = []
for _, row in top3.iterrows():
    phrase = TAKEAWAY_PHRASES.get(
        row["predictor"],
        f"{row['predictor']} has a statistically significant {'positive' if row['coefficient'] > 0 else 'negative'} effect on international enrolment.",
    )
    key_takeaways.append({
        "predictor": row["predictor"],
        "coefficient": float(row["coefficient"]),
        "phrase": phrase,
    })

# ─────────────────────────────────────────────────────────────────────────────
# INTERACTION ANALYSIS — does accreditation let a school charge more without
# losing international students? AACSB_Accredited x InternationalTuitionFee_CAD
# ─────────────────────────────────────────────────────────────────────────────

interaction_result = None
if "AACSB_Accredited" in X_clean.columns and "InternationalTuitionFee_CAD" in X_clean.columns:
    X_inter = X_clean.copy()
    X_inter["AACSB_x_Tuition"] = X_inter["AACSB_Accredited"] * X_inter["InternationalTuitionFee_CAD"]
    X_inter_final = sm.add_constant(X_inter)
    inter_model = sm.OLS(y_sqrt, X_inter_final).fit(cov_type="HC3")

    inter_coef = float(inter_model.params.get("AACSB_x_Tuition", 0))
    inter_p = float(inter_model.pvalues.get("AACSB_x_Tuition", 1))

    # Predicted enrolment across a tuition range, holding everything else at
    # its mean, for AACSB=0 vs AACSB=1 — the classic interaction-effect chart.
    tuition_col = "InternationalTuitionFee_CAD"
    tuition_range = np.linspace(X_clean[tuition_col].quantile(0.05), X_clean[tuition_col].quantile(0.95), 25)
    means = X_clean.mean()

    def predict_curve(aacsb_value):
        rows = []
        for fee in tuition_range:
            row = means.copy()
            row["AACSB_Accredited"] = aacsb_value
            row[tuition_col] = fee
            row["AACSB_x_Tuition"] = aacsb_value * fee
            rows.append(row)
        design = pd.DataFrame(rows)
        design = sm.add_constant(design, has_constant="add")
        design = design[X_inter_final.columns]  # match column order
        pred_sqrt = inter_model.predict(design)
        return (pred_sqrt ** 2).round(0).tolist()

    interaction_result = {
        "coefficient": inter_coef,
        "p_value": inter_p,
        "significant": inter_p < 0.05,
        "tuition_range": tuition_range.round(0).tolist(),
        "predicted_non_accredited": predict_curve(0),
        "predicted_accredited": predict_curve(1),
    }

# ─────────────────────────────────────────────────────────────────────────────
# GEOGRAPHIC SUMMARY — actual vs predicted enrolment aggregated by city,
# geocoded offline via geo_utils (geonamescache — no network calls, no rate
# limiting, no API key; verified 148/148 coverage on this dataset).
# ─────────────────────────────────────────────────────────────────────────────

city_info = merged.loc[combined.index, ["country", "city"]].rename(
    columns={"country": "Country", "city": "City"}
).copy()
city_info["actual"] = y_clean.values
city_info["predicted"] = predicted_actual_scale.values

city_agg = city_info.groupby(["Country", "City"], as_index=False).agg(
    avg_actual=("actual", "mean"),
    avg_predicted=("predicted", "mean"),
    n_universities=("actual", "count"),
)
city_agg["residual"] = city_agg["avg_actual"] - city_agg["avg_predicted"]

city_summary = []
skipped = []
for _, row in city_agg.iterrows():
    coords = get_city_coords(row["Country"], row["City"])
    if coords is None:
        skipped.append(f"{row['City']}, {row['Country']}")
        continue
    lat, lon = coords
    city_summary.append({
        "city": row["City"],
        "country": row["Country"],
        "lat": lat,
        "lon": lon,
        "avg_actual": round(float(row["avg_actual"]), 0),
        "avg_predicted": round(float(row["avg_predicted"]), 0),
        "residual": round(float(row["residual"]), 0),
        "n_universities": int(row["n_universities"]),
    })

print(f"\nGeocoded {len(city_summary)} / {len(city_agg)} cities for the map"
      + (f" (skipped: {skipped})" if skipped else ""))

# ─────────────────────────────────────────────────────────────────────────────
# EXPORT — everything the Flask dashboard needs, as one JSON file
# ─────────────────────────────────────────────────────────────────────────────

dashboard_data = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "diagnostics": {
        "r_squared": float(model.rsquared),
        "adj_r_squared": float(model.rsquared_adj),
        "f_statistic": float(model.fvalue),
        "f_pvalue": float(model.f_pvalue),
        "n_observations": int(model.nobs),
        "n_predictors": int(X_clean.shape[1]),
        "aic": float(model.aic),
        "bic": float(model.bic),
        "durbin_watson": float(sm.stats.stattools.durbin_watson(residuals)),
        "condition_number": cond_number,
    },
    "key_takeaways": key_takeaways,
    "interaction_analysis": interaction_result,
    "city_summary": city_summary,
    "significant_predictors": significant.to_dict(orient="records"),
    "non_significant_predictors": non_significant.to_dict(orient="records"),
    "vif_table": vif_df[vif_df["Feature"] != "const"].to_dict(orient="records"),
    "dropped_high_vif": high_vif_cols,
    "charts": {
        "residuals_vs_fitted": {
            "fitted": fitted.round(3).tolist(),
            "residuals": residuals.round(3).tolist(),
        },
        "actual_vs_predicted": {
            "actual": y_clean.round(0).tolist(),
            "predicted": predicted_actual_scale.round(0).tolist(),
        },
        "dv_distribution": {
            "raw": y_clean.tolist(),
            "sqrt": y_sqrt.round(3).tolist(),
        },
        "qq_plot": {
            "theoretical": qq_theoretical.round(3).tolist(),
            "sample": qq_sample.round(3).tolist(),
            "line_slope": float(qq_slope),
            "line_intercept": float(qq_intercept),
        },
    },
    "pipeline": {
        "sources": ["MySQL (Courses)", "Firebase Firestore (Universities)", "MongoDB Atlas (Cities)"],
        "n_courses": int(len(courses_df)),
        "n_universities": int(len(universities_df)),
        "n_cities": int(len(cities_df)),
    },
}

output_path = Path(os.environ.get("DASHBOARD_JSON_PATH", "./webapp/data/regression_results.json"))
output_path.parent.mkdir(parents=True, exist_ok=True)
with open(output_path, "w") as f:
    json.dump(dashboard_data, f, indent=2)

print(f"\nDashboard data written to: {output_path}")