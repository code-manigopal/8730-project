"""
00_create_processed_data.py
-----------------------------
STEP 0 of the pipeline (see /architecture in the dashboard).

Reads the 'Raw_Data' sheet, cleans and transforms it, and writes the
'Processed_Data' sheet back into the same workbook — course-type flags,
QS rank midpoints, GMAT/IELTS/TOEFL/PTE/Duolingo score buckets, and
derived PG/UG international student counts.

This is a pure ETL step: no regression runs here. Processed_Data is what
02_load_universities_firestore.py, 03_load_cities_mongodb.py, and
04_load_courses_mysql.py each read from and split across the three stores.
The regression itself lives in 05_merge_and_regress.py, which fetches the
data back from MySQL/Firestore/MongoDB rather than from this sheet directly
— Processed_Data exists only as the staging point before the 3-way split.

Run this first, once, whenever Raw_Data changes:

Usage:
    python 00_create_processed_data.py
"""

import pandas as pd
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.utils.dataframe import dataframe_to_rows

# ─────────────────────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────────────────────

DATA_PATH       = Path(__file__).parent.parent / "final_data" / "UniversitiesAndCityIndexes_Dataset.xlsx"
RAW_SHEET       = "Raw_Data"
PROCESSED_SHEET = "Processed_Data"

PASSTHROUGH_COLS = [
    'AcademicReputation', 'CitationsPerFaculty', 'EmploymentOutcomes',
    'EmployerReputation', 'FacultyStudentRatio', 'InternationalFacultyRatio',
    'InternationalResearchNetwork', 'InternationalStudentDiversity',
    'InternationalStudentRatio', 'Sustainability',
    'ClimateIndex2023', 'ClimateIndex2024', 'ClimateIndex2025',
    'CrimeRateIndex2023', 'CrimeRateIndex2024', 'CrimeRateIndex2025',
    'CostofLivingIndex2023', 'CostofLivingIndex2024', 'CostofLivingIndex2025',
    'RentIndex2023', 'RentIndex2024', 'RentIndex2025',
    'GroceriesIndex2023', 'GroceriesIndex2024', 'GroceriesIndex2025',
    'HealthCareIndex2023', 'HealthCareIndex2024', 'HealthCareIndex2025',
    'PollutionIndex2023', 'PollutionIndex2024', 'PollutionIndex2025',
]

QS_RANGE_MAP = {
    "251-275": 260, "301-350": 325, "701-710": 705, "721-730": 725,
    "731-740": 735, "741-750": 745, "781-790": 785, "801-850": 825,
    "851-900": 875, "901-950": 925, "951-1000": 975, "1001-1200": 1100,
    "1201-1400": 1300, "1401+": 1500, "1501+": 1600,
}


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _to_float(val):
    if val is None or str(val).strip() in ('', 'nan', 'None'): return None
    try: return float(str(val).replace('+', '').strip())
    except ValueError: return None

def safe_int(val):
    f = _to_float(val)
    return round(f) if f is not None else None

def adjust_qs_rank(val):
    s = str(val).strip() if val is not None else ''
    if s in QS_RANGE_MAP: return QS_RANGE_MAP[s]
    return _to_float(val)

def count_intakes(val):
    if val is None or str(val).strip() in ('', 'nan', 'None'): return 1
    return len(str(val).split(','))

def course_type_flags(val):
    ct = str(val).strip() if val else ''
    return {
        'Full-Time Course':         1 if ct == 'Full-Time' else 0,
        'Part-Time Course':         1 if ct == 'Part-Time' else 0,
        'Distance Learning Course': 1 if ct == 'Distance Learning' else 0,
        'Dual Degree Course':       1 if ct == 'Dual Degree' else 0,
        'Executive MBA Course':     1 if ct == 'Executive MBA' else 0,
    }

def gmat_rank(val):
    s = _to_float(val)
    if not s: return 0
    if s >= 700: return 10
    if s >= 680: return 9
    if s >= 650: return 8
    if s >= 620: return 7
    if s >= 600: return 6
    if s >= 580: return 5
    if s >= 550: return 4
    if s >= 520: return 3
    if s >= 500: return 2
    return 1

def ielts_rank(val):
    s = _to_float(val)
    if not s: return 0
    if s >= 8.0: return 10
    if s >= 7.5: return 9
    if s >= 7.0: return 8
    if s >= 6.5: return 7
    if s >= 6.0: return 6
    if s >= 5.5: return 5
    if s >= 5.0: return 4
    return 3

def toefl_rank(val):
    s = _to_float(val)
    if not s: return 0
    if s >= 110: return 10
    if s >= 105: return 9
    if s >= 100: return 8
    if s >= 95:  return 7
    if s >= 90:  return 6
    if s >= 85:  return 5
    if s >= 80:  return 4
    if s >= 75:  return 3
    if s >= 70:  return 2
    return 1

def pte_rank(val):
    s = _to_float(val)
    if not s: return 0
    if s >= 90: return 10
    if s >= 85: return 9
    if s >= 80: return 8
    if s >= 75: return 7
    if s >= 70: return 6
    if s >= 65: return 5
    if s >= 60: return 4
    if s >= 55: return 3
    if s >= 50: return 2
    return 1

def duolingo_rank(val):
    s = _to_float(val)
    if not s: return 0
    if s >= 140: return 10
    if s >= 130: return 9
    if s >= 125: return 8
    if s >= 120: return 7
    if s >= 115: return 6
    if s >= 110: return 5
    if s >= 105: return 4
    if s >= 100: return 3
    if s >= 95:  return 2
    return 1


# ─────────────────────────────────────────────────────────────────────────────
# READ RAW
# ─────────────────────────────────────────────────────────────────────────────

print(f"Reading: {DATA_PATH}")
df = pd.read_excel(DATA_PATH, sheet_name=RAW_SHEET, header=0)
df = df.dropna(how='all')

# Drop unnamed/empty columns that sometimes appear in exports
df = df.loc[:, ~df.columns.str.startswith('Unnamed')]

print(f"Raw rows: {len(df)}")





# ─────────────────────────────────────────────────────────────────────────────
# TRANSFORM
# ─────────────────────────────────────────────────────────────────────────────

rows = []

for _, r in df.iterrows():
    country = str(r.get('Country', '') or '').strip()
    city    = str(r.get('City',    '') or '').strip()
    univ    = str(r.get('UniversityName', '') or '').strip()
    course  = str(r.get('CourseName',     '') or '').strip()

    flags = course_type_flags(r.get('CourseType'))

    pg_pct_raw  = _to_float(r.get('Total PGStudents%'))
    pg_intl_raw = _to_float(r.get('PGInternationalStudents%'))
    total_intl  = _to_float(r.get('TotalInternationalStudents'))

    pg_pct  = round(pg_pct_raw  * 100) if pg_pct_raw  is not None else None
    ug_pct  = (100 - pg_pct)           if pg_pct      is not None else None
    pg_intl = round(pg_intl_raw * 100) if pg_intl_raw is not None else None
    ug_intl = (100 - pg_intl)          if pg_intl     is not None else None
    total_pg_intl = round(total_intl * pg_intl_raw) if (total_intl and pg_intl_raw) else None

    rows.append({
        'Country':                      r.get('Country'),
        'City':                         r.get('City'),
        'UniversityName':               r.get('UniversityName'),
        'CourseName':                   r.get('CourseName'),
        **flags,
        'NumberOfIntakes':              count_intakes(r.get('Intakes')),
        'Duration (Months)':            safe_int(r.get('Duration (Months)')),
        'InternationalTuitionFee_CAD':  _to_float(r.get('InternationalTuitionFee_CAD')),
        'AdjustedQSRank':               adjust_qs_rank(r.get('QSWorldUniversityRanking2026')),
        'MinimumGPARequirement':        _to_float(r.get('MinimumGPARequirement')),
        'GMAT_Req_Rank':                gmat_rank(r.get('GMAT')),
        'IELTS_Req_Rank':               ielts_rank(r.get('IELTS')),
        'TOEFL_Req_Rank':               toefl_rank(r.get('TOEFL')),
        'PTE_Req_Rank':                 pte_rank(r.get('PTE')),
        'Duolingo_Req_Rank':            duolingo_rank(r.get('DUOLINGO')),
        'AACSB_Accredited':             safe_int(r.get('AACSB_Accredited')),
        'AMBA_Accredited':              safe_int(r.get('AMBA_Accredited')),
        'EQUIS_Accredited':             safe_int(r.get('EQUIS_Accredited')),
        'TripleCrown':                  safe_int(r.get('TripleCrown')),
        'TotalStudents':                _to_float(r.get('TotalStudents')),
        'TotalUGStudents%':             ug_pct,
        'TotalPGStudents%':             pg_pct,
        'TotalInternationalStudents':   total_intl,
        'TotalPGInternationalStudents': total_pg_intl,
        'UGInternationalStudents%':     ug_intl,
        'PGInternationalStudents%':     pg_intl,
        'TotalFacultyStaff':            _to_float(r.get('TotalFacultyStaff')),
        'DomesticStaff%':               _to_float(r.get('DomesticStaff%')),
        'InternationalStaff%':          _to_float(r.get('InternationalStaff%')),
        **{col: _to_float(r.get(col)) for col in PASSTHROUGH_COLS},
    })

output_df = pd.DataFrame(rows)


# ─────────────────────────────────────────────────────────────────────────────
# WRITE PROCESSED SHEET BACK INTO SAME WORKBOOK
# ─────────────────────────────────────────────────────────────────────────────

wb = load_workbook(DATA_PATH)

# Remove any sheets that will be recreated — avoids corruption from prior runs
for _sheet in [PROCESSED_SHEET, "RegressionSummary"]:
    if _sheet in wb.sheetnames:
        del wb[_sheet]

ws = wb.create_sheet(PROCESSED_SHEET)

for r_idx, row in enumerate(dataframe_to_rows(output_df, index=False, header=True), 1):
    for c_idx, value in enumerate(row, 1):
        ws.cell(row=r_idx, column=c_idx, value=value)

# Keep Raw_Data first, Processed_Data second
wb.move_sheet(PROCESSED_SHEET, offset=-(len(wb.sheetnames) - 2))

wb.save(DATA_PATH)

print(f"Done. '{PROCESSED_SHEET}' written → {DATA_PATH}  ({len(output_df)} rows × {len(output_df.columns)} cols)")

print("\nNext steps: run 02_load_universities_firestore.py, 03_load_cities_mongodb.py, "
      "and 04_load_courses_mysql.py to split Processed_Data across the three stores.")
