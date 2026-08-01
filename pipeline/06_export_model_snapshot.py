"""
06_export_model_snapshot.py
-----------------------------
Builds webapp/data/model_snapshot.json — the flat, model-ready table the
Interactive "Build Your Model" feature reads. This is a manual-snapshot
design on purpose: the interactive feature doesn't need live database
calls, so it works the same whether the dashboard runs locally or is
deployed somewhere that can't reach your local MySQL.

Run this once whenever Processed_Data changes, then redeploy/re-copy
webapp/data/model_snapshot.json.

Bakes in the column rules already decided for this feature:
  - Leakage columns are excluded entirely (not even shown as an option)
  - One column from each perfectly-collinear pair is marked disabled,
    with a reason, rather than excluded — so the UI can explain why
  - Course-type dummies are flagged exempt from the VIF auto-drop,
    matching the published model's logic

Usage:
    python 06_export_model_snapshot.py
"""

from pathlib import Path
import json
import pandas as pd

DATA_PATH = Path(__file__).parent.parent / "final_data" / "UniversitiesAndCityIndexes_Dataset.xlsx"
OUTPUT_PATH = Path(__file__).parent.parent / "webapp" / "data" / "model_snapshot.json"
PROCESSED_SHEET = "Processed_Data"

DEPENDENT_VARIABLE = "TotalPGInternationalStudents"

# Never shown as an option — structurally derived from the dependent variable
LEAKAGE_COLUMNS = [
    "TotalInternationalStudents",
    "InternationalStudentRatio",
    "UGInternationalStudents%",
    "PGInternationalStudents%",
]

# Reference category for course type — excluded the same way the published
# model excludes it (dummy variable trap)
REFERENCE_CATEGORY = "Full-Time Course"

# One column shown disabled, with a reason, from each perfectly-collinear pair
COLLINEAR_DISABLED = {
    "TotalUGStudents%": "Always sums to 100% with TotalPGStudents% — including both would break the model.",
    "DomesticStaff%": "Always sums to 100% with InternationalStaff% — including both would break the model.",
    "GroceriesIndex2025": "Near-perfectly correlated with CostofLivingIndex2025 across all cities — including both causes near-infinite collinearity.",
}

COURSE_TYPE_DUMMIES = [
    "Part-Time Course", "Distance Learning Course", "Dual Degree Course", "Executive MBA Course",
]

CATEGORIES = {
    "Program Structure": [
        "Part-Time Course", "Distance Learning Course", "Dual Degree Course", "Executive MBA Course",
        "NumberOfIntakes", "Duration (Months)", "InternationalTuitionFee_CAD",
    ],
    "Academic & Institutional Quality": [
        "AdjustedQSRank", "MinimumGPARequirement", "GMAT_Req_Rank",
        "AACSB_Accredited", "AMBA_Accredited", "EQUIS_Accredited", "TripleCrown",
    ],
    "Admission Language Requirements": [
        "IELTS_Req_Rank", "TOEFL_Req_Rank", "PTE_Req_Rank", "Duolingo_Req_Rank",
    ],
    "Student & Staff Composition": [
        "TotalStudents", "TotalUGStudents%", "TotalPGStudents%",
        "TotalFacultyStaff", "DomesticStaff%", "InternationalStaff%",
    ],
    "Global Exposure & Outcomes": [
        "AcademicReputation", "CitationsPerFaculty", "EmploymentOutcomes", "EmployerReputation",
        "FacultyStudentRatio", "InternationalFacultyRatio", "InternationalResearchNetwork",
        "InternationalStudentDiversity", "Sustainability",
    ],
    "City Environment": [
        "ClimateIndex2025", "CrimeRateIndex2025", "CostofLivingIndex2025",
        "RentIndex2025", "GroceriesIndex2025", "HealthCareIndex2025", "PollutionIndex2025",
    ],
}

DESCRIPTIONS = {
    "Part-Time Course": "part-time course scheduling",
    "Distance Learning Course": "distance/online learning delivery",
    "Dual Degree Course": "dual degree program structure",
    "Executive MBA Course": "Executive MBA program structure",
    "NumberOfIntakes": "how many intakes per year the program offers",
    "Duration (Months)": "program length in months",
    "InternationalTuitionFee_CAD": "international tuition fee",
    "AdjustedQSRank": "QS World University Ranking",
    "MinimumGPARequirement": "minimum GPA admission requirement",
    "GMAT_Req_Rank": "GMAT score requirement (selectivity)",
    "AACSB_Accredited": "AACSB accreditation status",
    "AMBA_Accredited": "AMBA accreditation status",
    "EQUIS_Accredited": "EQUIS accreditation status",
    "TripleCrown": "Triple Crown accreditation (AACSB+AMBA+EQUIS)",
    "IELTS_Req_Rank": "IELTS score requirement",
    "TOEFL_Req_Rank": "TOEFL score requirement",
    "PTE_Req_Rank": "PTE score requirement",
    "Duolingo_Req_Rank": "Duolingo English Test requirement",
    "TotalStudents": "total student body size",
    "TotalUGStudents%": "share of students who are undergraduate",
    "TotalPGStudents%": "share of students who are postgraduate",
    "TotalFacultyStaff": "total faculty/staff headcount",
    "DomesticStaff%": "share of staff who are domestic",
    "InternationalStaff%": "share of staff who are international",
    "AcademicReputation": "academic reputation score",
    "CitationsPerFaculty": "research citations per faculty member",
    "EmploymentOutcomes": "graduate employment outcomes score",
    "EmployerReputation": "employer reputation score",
    "FacultyStudentRatio": "faculty-to-student ratio",
    "InternationalFacultyRatio": "share of faculty who are international",
    "InternationalResearchNetwork": "international research network strength",
    "InternationalStudentDiversity": "existing international student diversity",
    "Sustainability": "institutional sustainability score",
    "ClimateIndex2025": "city climate index",
    "CrimeRateIndex2025": "city crime rate index",
    "CostofLivingIndex2025": "city cost of living index",
    "RentIndex2025": "city rent index",
    "GroceriesIndex2025": "city groceries cost index",
    "HealthCareIndex2025": "city healthcare quality index",
    "PollutionIndex2025": "city pollution index",
}


def build_column_metadata(available_columns):
    columns = []
    for cat_name, cols in CATEGORIES.items():
        for col in cols:
            if col not in available_columns:
                continue
            columns.append({
                "name": col,
                "category": cat_name,
                "description": DESCRIPTIONS.get(col, col),
                "disabled": col in COLLINEAR_DISABLED,
                "disabled_reason": COLLINEAR_DISABLED.get(col),
                "is_course_dummy": col in COURSE_TYPE_DUMMIES,
            })
    return columns


def main():
    print(f"Reading: {DATA_PATH} [{PROCESSED_SHEET}]")
    df = pd.read_excel(DATA_PATH, sheet_name=PROCESSED_SHEET)

    keep_cols = [DEPENDENT_VARIABLE] + [
        c for cat_cols in CATEGORIES.values() for c in cat_cols if c in df.columns
    ]
    model_df = df[keep_cols].copy()

    # Same cleaning as the published model: drop rows missing the DV,
    # median-fill any remaining predictor gaps, coerce to numeric.
    model_df = model_df.dropna(subset=[DEPENDENT_VARIABLE])
    model_df = model_df.fillna(model_df.median(numeric_only=True))
    for c in model_df.columns:
        model_df[c] = pd.to_numeric(model_df[c], errors="coerce")
    model_df = model_df.dropna()

    print(f"Snapshot rows: {len(model_df)}")

    snapshot = {
        "dependent_variable": DEPENDENT_VARIABLE,
        "reference_category": REFERENCE_CATEGORY,
        "course_type_dummies": COURSE_TYPE_DUMMIES,
        "columns": build_column_metadata(model_df.columns),
        "records": model_df.to_dict(orient="records"),
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w") as f:
        json.dump(snapshot, f)

    print(f"Done. Wrote {len(snapshot['columns'])} column definitions and "
          f"{len(snapshot['records'])} rows to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
