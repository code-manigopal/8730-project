"""
04_load_courses_mysql.py
--------------------------
Reads the 'Processed_Data' sheet (one row per course) and inserts each row
into the MySQL 'Courses' table, computing UniversityID / CityID with the
same slug scheme used by the Firestore and MongoDB loaders so all three
stores agree on the same IDs independently.

Prereqs:
    pip install mysql-connector-python pandas openpyxl python-dotenv --break-system-packages

    Run 01_CreateCoursesSchema.sql in MySQL Workbench first (creates the
    university_enrolment_db.Courses table).

    Copy .env.example to .env and set MYSQL_HOST / MYSQL_PORT / MYSQL_USER /
    MYSQL_PASSWORD / MYSQL_DATABASE. .env is gitignored.

Usage:
    python 04_load_courses_mysql.py
"""

from pathlib import Path
import os
import pandas as pd
import mysql.connector
from dotenv import load_dotenv

from id_utils import university_id, city_id

load_dotenv()

DATA_PATH = Path(__file__).parent.parent / "final_data" / "UniversitiesAndCityIndexes_Dataset.xlsx"
PROCESSED_SHEET = "Processed_Data"

MYSQL_CONFIG = {
    "host":     os.environ["MYSQL_HOST"],
    "port":     int(os.environ["MYSQL_PORT"]),
    "user":     os.environ["MYSQL_USER"],
    "password": os.environ["MYSQL_PASSWORD"],
    "database": os.environ["MYSQL_DATABASE"],
}

# Processed_Data's 5 one-hot course-type flag columns -> single CourseType value
COURSE_TYPE_FLAG_COLS = {
    "Full-Time Course":         "Full-Time",
    "Part-Time Course":         "Part-Time",
    "Distance Learning Course": "Distance Learning",
    "Dual Degree Course":       "Dual Degree",
    "Executive MBA Course":     "Executive MBA",
}

INSERT_SQL = """
    INSERT INTO Courses
        (UniversityID, CityID, CourseName, CourseType,
         NumberOfIntakes, DurationMonths, InternationalTuitionFeeCAD)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
        NumberOfIntakes            = VALUES(NumberOfIntakes),
        DurationMonths             = VALUES(DurationMonths),
        InternationalTuitionFeeCAD = VALUES(InternationalTuitionFeeCAD)
"""


def resolve_course_type(row) -> str:
    for col, label in COURSE_TYPE_FLAG_COLS.items():
        if row.get(col) == 1:
            return label
    return "Full-Time"  # fallback; shouldn't happen if flags are exclusive


def main():
    print(f"Reading: {DATA_PATH} [{PROCESSED_SHEET}]")
    df = pd.read_excel(DATA_PATH, sheet_name=PROCESSED_SHEET)

    conn = mysql.connector.connect(**MYSQL_CONFIG)
    cursor = conn.cursor()

    rows_to_insert = []
    for _, row in df.iterrows():
        uid = university_id(row["UniversityName"])
        cid = city_id(row["Country"], row["City"])
        course_type = resolve_course_type(row)

        duration = None if pd.isna(row["Duration (Months)"]) else int(row["Duration (Months)"])
        fee = None if pd.isna(row["InternationalTuitionFee_CAD"]) else float(row["InternationalTuitionFee_CAD"])

        rows_to_insert.append((
            uid, cid, row["CourseName"], course_type,
            int(row["NumberOfIntakes"]), duration, fee,
        ))

    cursor.executemany(INSERT_SQL, rows_to_insert)
    conn.commit()

    print(f"Done. Inserted/updated {cursor.rowcount if cursor.rowcount > 0 else len(rows_to_insert)} "
          f"rows in MySQL table 'Courses' (from {len(df)} Processed_Data rows).")

    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()
