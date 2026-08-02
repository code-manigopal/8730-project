# Factors Influencing International Students in Choosing Business Graduate Programs from Universities in Developed Countries

University of Windsor, Master of Management (Business Data Analytics)

A course-level regression analysis of what drives international postgraduate
enrolment in MBA/MoM programs worldwide — built as a multi-database pipeline
(MySQL, Firebase/Firestore, MongoDB Atlas) with a Flask dashboard, deployed
publicly, for presenting results.

**Live dashboard:** https://eight730-project.onrender.com/

---

## Team

| Member | Data Ownership |
|---|---|
| Mohammad Seam Ansharey | Business accreditation (AACSB/AMBA/EQUIS/Triple Crown) & English language requirements (IELTS/TOEFL/PTE/Duolingo) |
| Kanaga Manikandan Gopal | University course and fee information (course type, intakes, duration, tuition) |
| Aparajita Sarkar | University attributes (QS rankings, citations per faculty, PG international students %, staff composition) |
| Thanh Thien Huynh | City-level indexes (crime rate, cost of living, healthcare, climate, pollution — Numbeo, 2023–2025) |

## The Question

Do stricter admission standards deter international postgraduate applicants,
or does academic rigor itself act as a quality signal that *attracts* them?
The model resolves this in favor of the latter: institutional quality,
global research exposure, and career outcomes are the dominant drivers —
not tuition cost or program scheduling.

## Deliverables

| Deliverable | Location |
|---|---|
| Code & documentation | This repository |
| Live interactive dashboard | https://eight730-project.onrender.com/ |
| Technical report (APA 7) | `Group3_Final_Project_Report.docx` |
| Business presentation slides | `BSMM8730_Group3_Final_Presentation.pptx` |
| Session build log | `PROMPT_NOTES.md` |

## Folder Structure

```
DataAcquistionAndManagement/
├── README.md                     — this file
├── PROMPT_NOTES.md               — session log of how this pipeline was built
├── .env.example                  — copy to .env and fill in real credentials
├── .env                          — your real credentials (gitignored)
├── .gitignore
├── serviceAccountKey.json        — Firebase service account key (gitignored)
│
├── final_data/
│   └── UniversitiesAndCityIndexes_Dataset.xlsx
│       Raw_Data      — 1,031 course-level rows, 58 source columns
│       Processed_Data — cleaned/transformed, written by 00_create_processed_data.py
│
├── data_collection/               — per-teammate raw scraping work (source of Raw_Data)
│   ├── resources/                 — raw scraped files, one set per team member
│   └── scripts/                   — the scrapers that produced them
│
├── pipeline/                      — the ETL + multi-DB + regression pipeline
│   ├── 00_create_processed_data.py   STEP 0: Raw_Data -> Processed_Data (pure ETL)
│   ├── 01_CreateCoursesSchema.sql    STEP 1: MySQL Courses table DDL
│   ├── 02_load_universities_firestore.py   STEP 2: -> Firestore
│   ├── 03_load_cities_mongodb.py           STEP 3: -> MongoDB Atlas
│   ├── 04_load_courses_mysql.py            STEP 4: -> MySQL
│   ├── 05_merge_and_regress.py       STEP 5: fetch all 3 -> regress -> export dashboard JSON (incl. Q-Q plot data)
│   ├── 06_export_model_snapshot.py   STEP 6: Processed_Data -> flat snapshot for Build Your Model
│   ├── id_utils.py                   shared slug-based ID scheme (Courses/Universities/Cities agree independently)
│   └── geo_utils.py                  offline city geocoding (geonamescache — no live API calls)
│
└── webapp/                        — Flask dashboard, deployed on Render
    ├── app.py
    ├── model_builder.py               fits custom models for the Build Your Model page
    ├── requirements.txt                production dependencies (flask, gunicorn, pandas, numpy, statsmodels)
    ├── Procfile                        tells Render to run `gunicorn app:app`
    ├── data/regression_results.json   written by 05_merge_and_regress.py
    ├── data/model_snapshot.json       written by 06_export_model_snapshot.py
    ├── templates/  (team, data_sources, pre_preparation, architecture,
    │                dashboard, build_model, interaction, geography, limitations)
    └── static/ (css, js, img/team)
```

## Site Map (Navigation Order)

Team → Dashboard → Interaction Analysis → Build Your Model → Data Sources →
Pre-Preparation → Pipeline → Geography → Limitations

## Design

The dashboard's visual theme (green/white palette, rounded pill buttons and
switches) is modeled on Desjardins' real public brand colors. Typography is
**Nunito Sans** (headings) and **Inter** (body) — the closest freely-licensed
match to Desjardins' actual logo typeface character, since the real one
(resembling TT Chocolates) is a paid font not available for free embedding.

## Why Three Databases

| Store | Holds | Why this store |
|---|---|---|
| **MySQL** | Courses (1,031 rows) | Genuinely relational — course-level records referencing a university and city by ID |
| **Firebase Firestore** | Universities (197 docs) | Document store — one profile per university (QS rank, accreditation, admission requirements) |
| **MongoDB Atlas** | Cities (148 docs) | Document store — one profile per city (3 years of livability indexes) |

`Courses.UniversityID` and `Universities.CityID` are soft references (slug
IDs generated by `id_utils.py`) — no cross-engine foreign key constraint is
possible, so the **merge script** (`05_merge_and_regress.py`) is what
actually joins the three stores back together before modeling.

## Setup — Running the Pipeline From Scratch

1. **Install dependencies:**
   ```
   pip install pandas numpy openpyxl statsmodels mysql-connector-python ^
       firebase-admin pymongo python-dotenv geonamescache flask scipy --break-system-packages
   ```

2. **Configure credentials:** copy `.env.example` to `.env` and fill in your
   real MySQL / Firebase / MongoDB Atlas details. `.env` is gitignored —
   never commit it.

3. **Provision the three stores** (one-time):
   - MySQL: run `pipeline/01_CreateCoursesSchema.sql` in MySQL Workbench
   - Firebase: create a Firestore database, download a service account key
     from Project Settings → Service Accounts, save it as
     `serviceAccountKey.json` at the project root
   - MongoDB Atlas: create a free M0 cluster and a database (name matches
     `MONGODB_DB_NAME` in `.env`)

4. **Run the pipeline, in order:**
   ```
   python pipeline/00_create_processed_data.py       # Raw_Data -> Processed_Data
   python pipeline/02_load_universities_firestore.py  # -> Firestore
   python pipeline/03_load_cities_mongodb.py          # -> MongoDB
   python pipeline/04_load_courses_mysql.py           # -> MySQL
   python pipeline/05_merge_and_regress.py            # fetch all 3 -> regress -> dashboard JSON
   python pipeline/06_export_model_snapshot.py         # snapshot for the interactive Build Your Model page
   ```

5. **Run the dashboard locally:**
   ```
   cd webapp
   python app.py
   ```
   Open `http://127.0.0.1:5000`. Or visit the deployed version directly:
   https://eight730-project.onrender.com/

Re-running step 5 (`05_merge_and_regress.py`) at any point refreshes
`webapp/data/regression_results.json` — hit the dashboard's "Refresh data"
button afterward (local use only; see Deploying below), no server restart needed.

## Build Your Model (Interactive)

The `/build-model` page lets a visitor pick their own predictor columns, optionally
add an interaction term, and fit a live regression against the same 780
observations behind the published model — then see it compared side by side
(R², AIC delta) and read an auto-generated research question for whatever
combination they picked.

Design rules baked in:
- **Leakage columns are never shown** — not even as a disabled option, since
  they're structurally invalid, not just usually a bad idea.
- **Collinear-pair columns** (e.g. `TotalUGStudents%`/`TotalPGStudents%`) are
  shown but disabled, with a hover tooltip explaining why.
- **VIF > 10 is auto-dropped after fitting**, not before — since which columns
  end up collinear depends on the exact combination selected. The result panel
  shows what got dropped and why.
- **Language is always correlational** ("is associated with"), never causal —
  this is observational data, not an experiment.

This feature reads `webapp/data/model_snapshot.json` (built by
`pipeline/06_export_model_snapshot.py`) rather than querying the databases
live — same manual-snapshot design as the main dashboard, so it works
identically whether the app runs locally or is deployed.

## Deploying

The dashboard is designed to run without any live database connection —
everything it reads (`regression_results.json`, `model_snapshot.json`) is a
committed snapshot, generated once locally by the pipeline scripts. That's
what makes it deployable to a free host with no database setup on the host
side at all. **This project is deployed at https://eight730-project.onrender.com/.**

### 1. Push the code to GitHub

```
git add .
git commit -m "Ready for deployment"
git push
```

Make sure both `webapp/data/regression_results.json` and
`webapp/data/model_snapshot.json` are committed — Render only gets what's in
the repo, it can't run your pipeline scripts or reach your local databases.

### 2. Deploy on Render (free tier)

1. Go to [render.com](https://render.com) and sign in (GitHub login is easiest)
2. **New +** → **Web Service** → connect this repo
3. Fill in:
   - **Root Directory**: `webapp`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app` (already in `Procfile`, Render should detect it automatically)
   - **Instance Type**: Free
4. Click **Create Web Service** — Render builds and gives you a public URL

Render assigns the port via a `$PORT` environment variable, which `app.py`
already reads (`os.environ.get("PORT", 5000)`), so no extra configuration is
needed there.

### 3. What won't work once deployed

The Dashboard's **"Refresh data"** button re-fetches from MySQL/Firestore/
MongoDB live — that only works when running locally, since the MySQL
instance isn't reachable from the internet. This is expected, not a bug:
the deployed site is a snapshot by design. To update the live site's data,
rerun the pipeline locally and push the updated JSON files, then Render
redeploys automatically.

**Free tier note:** the service spins down after ~15 minutes of no traffic;
the next visit takes 30–50 seconds to wake up. Worth opening the URL a few
minutes before a live demo so it's already warm.

## Known Limitations

See the **Limitations** and **Pre-Preparation** pages on the dashboard for
the full detail. In short:

- `TotalPGInternationalStudents` is university-wide postgraduate
  international enrolment, not broken out by school — used as a proxy for
  Business program demand specifically, since that level of granularity
  isn't publicly available.
- The rebuilt multi-database pipeline reconstructs ~780 observations vs.
  the original single-workbook run's 783, due to a handful of natural-key
  upsert collisions during the store split — not a methodology change.
- The regression script applies median imputation to any predictor still
  missing after dropping DV-missing rows — a fallback present since the
  earliest version of the pipeline, worth reconciling as a team (see
  Pre-Preparation page for detail).
- The original scope targeted all 39,807 graduate courses worldwide per QS;
  Selenium scraping at scale triggered Cloudflare bot protection, so scope
  was narrowed to Business Graduate programs at public universities in
  developed countries. See the Limitations page for the full explanation.

## Tech Stack

MySQL &middot; Firebase (Firestore) &middot; MongoDB Atlas &middot; Python
(pandas, statsmodels, scipy, mysql-connector-python, firebase-admin, pymongo) &middot;
Flask &middot; Chart.js &middot; Render (deployment)
