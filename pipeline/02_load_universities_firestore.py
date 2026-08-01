"""
02_load_universities_firestore.py
----------------------------------
Reads the 'Processed_Data' sheet, dedupes down to one row per University
(the university-level columns repeat once per course today), and writes
each as a document into Firestore collection 'Universities'.

Prereqs:
    pip install firebase-admin pandas openpyxl python-dotenv --break-system-packages

    Firebase Console -> Project settings -> Service accounts ->
    Generate new private key -> save the downloaded file anywhere OUTSIDE
    the repo (or inside it, protected by .gitignore) -> copy .env.example
    to .env and set FIREBASE_SERVICE_ACCOUNT_PATH to that file's path.
    .env is gitignored; only .env.example ever gets committed.

Usage:
    python 02_load_universities_firestore.py
"""

from pathlib import Path
import os
import pandas as pd
import firebase_admin
from firebase_admin import credentials, firestore
from dotenv import load_dotenv

from id_utils import university_id, city_id

load_dotenv()

DATA_PATH = Path(__file__).parent.parent / "final_data" / "UniversitiesAndCityIndexes_Dataset.xlsx"
PROCESSED_SHEET = "Processed_Data"
SERVICE_ACCOUNT = Path(os.environ["FIREBASE_SERVICE_ACCOUNT_PATH"])

# Processed_Data column -> Firestore field name (renamed to drop '%' / spaces)
UNIVERSITY_FIELD_MAP = {
    "AdjustedQSRank":                 "adjusted_qs_rank",
    "MinimumGPARequirement":          "min_gpa_requirement",
    "GMAT_Req_Rank":                  "gmat_req_rank",
    "IELTS_Req_Rank":                 "ielts_req_rank",
    "TOEFL_Req_Rank":                 "toefl_req_rank",
    "PTE_Req_Rank":                   "pte_req_rank",
    "Duolingo_Req_Rank":              "duolingo_req_rank",
    "AACSB_Accredited":               "aacsb_accredited",
    "AMBA_Accredited":                "amba_accredited",
    "EQUIS_Accredited":               "equis_accredited",
    "TripleCrown":                    "triple_crown",
    "TotalStudents":                  "total_students",
    "TotalUGStudents%":               "total_ug_students_pct",
    "TotalPGStudents%":               "total_pg_students_pct",
    "TotalInternationalStudents":     "total_international_students",
    "TotalPGInternationalStudents":   "total_pg_international_students",
    "UGInternationalStudents%":       "ug_international_students_pct",
    "PGInternationalStudents%":       "pg_international_students_pct",
    "TotalFacultyStaff":              "total_faculty_staff",
    "DomesticStaff%":                 "domestic_staff_pct",
    "InternationalStaff%":            "international_staff_pct",
    "AcademicReputation":             "academic_reputation",
    "CitationsPerFaculty":            "citations_per_faculty",
    "EmploymentOutcomes":             "employment_outcomes",
    "EmployerReputation":             "employer_reputation",
    "FacultyStudentRatio":            "faculty_student_ratio",
    "InternationalFacultyRatio":      "international_faculty_ratio",
    "InternationalResearchNetwork":   "international_research_network",
    "InternationalStudentDiversity":  "international_student_diversity",
    "InternationalStudentRatio":      "international_student_ratio",
    "Sustainability":                 "sustainability",
}


def main():
    print(f"Reading: {DATA_PATH} [{PROCESSED_SHEET}]")
    df = pd.read_excel(DATA_PATH, sheet_name=PROCESSED_SHEET)

    # One row per university — these columns repeat identically across
    # every course row for the same school, so first() is safe.
    univ_cols = ["Country", "City", "UniversityName"] + list(UNIVERSITY_FIELD_MAP)
    univ_df = df[univ_cols].drop_duplicates(subset=["UniversityName"], keep="first")

    print(f"Universities to load: {len(univ_df)} (from {len(df)} course rows)")

    cred = credentials.Certificate(str(SERVICE_ACCOUNT))
    firebase_admin.initialize_app(cred)
    db = firestore.client()

    batch = db.batch()
    batch_count = 0
    total_written = 0

    for _, row in univ_df.iterrows():
        uid = university_id(row["UniversityName"])
        cid = city_id(row["Country"], row["City"])

        doc = {
            "university_name": row["UniversityName"],
            "city_id": cid,  # soft reference -> Cities collection in MongoDB
        }
        for src_col, field_name in UNIVERSITY_FIELD_MAP.items():
            val = row[src_col]
            doc[field_name] = None if pd.isna(val) else val

        doc_ref = db.collection("Universities").document(uid)
        batch.set(doc_ref, doc)
        batch_count += 1
        total_written += 1

        # Firestore batched writes cap at 500 operations
        if batch_count == 500:
            batch.commit()
            batch = db.batch()
            batch_count = 0

    if batch_count > 0:
        batch.commit()

    print(f"Done. Wrote {total_written} documents to Firestore collection 'Universities'.")


if __name__ == "__main__":
    main()
