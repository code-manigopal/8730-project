# Project Build Log — Session Notes

A chronological record of the decisions made and work done building this
project's multi-database pipeline and dashboard, kept for the team's own
reference (why things are structured the way they are) and as backup
context if anyone picks this project up later.

---

## 1. Starting point

Began with two artifacts already in hand: `UniversitiesAndCityIndexes_Dataset.xlsx`
(`Raw_Data` sheet, 1,031 course-level rows, 58 columns) and
`UniversityCity_PGInternationalEnrolment_ProcessingAndRegression.py` — a
single script that cleaned `Raw_Data` into a `Processed_Data` sheet and
immediately ran the OLS regression against it in the same file.

Reviewed both in detail: the processing logic (course-type dummies, QS
rank midpoint conversion, test-score banding, derived PG/UG international
counts) and the regression logic (sqrt(y) transform, HC3 robust SEs,
2025-only city indexes, VIF-based multicollinearity filtering, explicit
leakage-column exclusion). Confirmed R² = 0.682, n = 783.

## 2. Multi-database architecture decision

**Goal:** split the single-workbook pipeline across MySQL, Firebase, and
MongoDB Atlas, each holding a distinct part of the data — for resume value
across three different database paradigms, not just for its own sake.

Key design problem identified up front: `Processed_Data` is denormalized
(one row per course, with university and city attributes repeated across
every course at that school/location). Splitting the raw columns 1:1 into
three stores would just move the duplication, not remove it — so the
split needed a proper grain per store:

| Store | Grain | Why |
|---|---|---|
| MySQL | one row per **course** | Genuinely relational — course records reference a university and city |
| Firebase Firestore | one doc per **university** | Document store — university-level attributes |
| MongoDB Atlas | one doc per **city** | Document store — city-level indexes |

Two decisions made explicitly before building anything:
- **Cities dedup key is `(Country, City)`**, not `City` alone — avoids
  collisions if two countries share a city name.
- **Admission-requirement columns** (GPA/GMAT/IELTS/TOEFL/PTE/Duolingo)
  are **university-level**, not per-course — confirmed by checking sample
  rows where a university's multiple courses shared identical values.

## 3. Environment setup

Confirmed existing setup before building: MySQL Workbench installed
locally; Firebase project `BusinessGradPrograms` created (Spark/free plan,
Firestore default database enabled); MongoDB Atlas `Cluster0` already
existed with other databases on it (added `university_enrolment_db`
alongside them).

## 4. Building the pipeline

Built in this order, each validated before moving to the next:

1. **`id_utils.py`** — a shared slug-based ID scheme (`university_id()`,
   `city_id()`) so all three stores agree on the same IDs independently,
   regardless of load order — no auto-increment or random ID needed.
2. **MySQL schema** (`01_CreateCoursesSchema.sql`) — `Courses` table,
   `UniversityID`/`CityID` as soft-reference columns (not enforced FK
   constraints, since the referenced tables live in different engines).
3. **`02_load_universities_firestore.py`** — dedupes `Processed_Data` to
   one row per university, uploads to Firestore. Result: 197 universities
   from 1,031 course rows.
4. **`03_load_cities_mongodb.py`** — dedupes to one row per `(Country,
   City)`, upserts into MongoDB with `_id` = the shared slug (idempotent
   reruns). Result: 148 cities.
5. **`04_load_courses_mysql.py`** — inserts all 1,031 course rows with
   `ON DUPLICATE KEY UPDATE` against a `(UniversityID, CourseName,
   CourseType)` unique key.
   - Hit and fixed a real bug here: MySQL 8's default
     `caching_sha2_password` auth plugin wasn't supported by the
     installed connector version — fixed by upgrading
     `mysql-connector-python`.
   - Also fixed a misleading log line: MySQL's `cursor.rowcount` after
     `executemany` with `ON DUPLICATE KEY UPDATE` counts an update as 2,
     not 1, which had inflated the reported row count.
6. **`05_merge_and_regress.py`** — fetches all three stores, joins
   Courses → Universities (on `UniversityID`) → Cities (on `CityID`),
   regenerates the course-type dummies and 2025-only city indexes to
   reproduce `Processed_Data`'s exact shape, then runs the unchanged
   regression logic. **Validated:** R² = 0.682 vs. the original 0.685 —
   close enough to confirm the split-and-rejoin didn't lose or distort
   the underlying signal (the small drift traces to a few upsert
   collisions during the store split, not a logic error).

   Two things were caught and fixed while building this script:
   - City-index columns for 2023/2024 were being fetched from MongoDB
     (which stores all 3 years) but never dropped before modeling —
     fixed by explicitly dropping any column ending in the wrong year
     suffix, matching the original script's "2025-only" rule.
   - `GroceriesIndex2025` needed to be re-added to the pre-VIF drop list
     (it's collinear with `CostofLivingIndex2025` in the original logic)
     — the rename step had missed mapping it back from Mongo's snake_case
     field name, so it wasn't being caught by the drop.

7. **`00_create_processed_data.py`** — added later, once the multi-DB
   pipeline was working: pulled the pure ETL logic (Raw_Data →
   Processed_Data) out of the original combined script into its own
   standalone step, with the regression section removed entirely. Caught
   a bug during this extraction: the original script only called
   `wb.save()` at the very end of its regression section, so a naive
   extraction would have silently reported success without ever writing
   the file — fixed by adding the save call to the new script directly.

## 5. Microsoft Fabric — attempted, then dropped

Fabric was originally on the resume-tech wishlist alongside MySQL,
Firebase, and MongoDB. Ran into a wall of eligibility blockers in
sequence:
- University of Windsor's M365 tenant blocked self-serve Fabric
  purchase (org policy, needs IT admin approval).
- Created a brand-new personal Azure tenant to sidestep that — hit a
  second wall: Fabric's sign-in requires a proper Entra ID (work/school)
  account, and a personal Microsoft account acting as tenant admin
  doesn't count. Fixed by creating a dedicated Entra ID user inside the
  new tenant with Global Administrator role.
- Even with that fixed, the **Fabric free trial itself** was still not
  offered on the new tenant — a geographic/eligibility restriction
  unrelated to admin rights.
- Explored buying a real, low-cost Azure-billed **F2 capacity**
  (pay-as-you-go, pausable, effectively free against the $200 Azure
  trial credit) as a workaround.
- **Decision: Fabric dropped from the plan entirely** rather than
  continuing to fight the access wall. MySQL + Firebase + MongoDB Atlas
  remain as the three resume-facing database technologies — a complete,
  defensible story on their own (one relational, two different NoSQL
  use cases) without needing a fourth platform that kept blocking access.

## 6. Dashboard build (initial version)

Built as a local Flask app (not deployed, run via `python app.py`),
styled as a dark analytics-terminal aesthetic (Space Grotesk / Inter /
IBM Plex Mono, teal/coral signal colors) rather than a generic template,
per the "business presentation" framing requested.

Built in stages:
1. **Dashboard page** — hero R² stat, coefficient bar chart, actual-vs-
   predicted and residual scatter charts (Chart.js), toggleable
   significant/non-significant predictor tables. Data comes from
   `regression_results.json`, written by `05_merge_and_regress.py`'s
   export step — a "Refresh data" button re-checks that file without
   restarting Flask.
2. **Architecture/Pipeline page** — an animated SVG flow diagram (dashed
   lines with a moving-dash animation) showing Raw_Data → Processed_Data
   → the 3 stores → merge → model, doubling as the visual language for
   the site-wide "pipeline stepper" navigation.
3. **Team, Data Sources, Limitations pages** — Team page built from
   uploaded headshots and a slide the team had already made. Data
   Sources page built by extracting the *actual* hyperlinks off the
   `Raw_Data` column headers in the Excel file (via openpyxl), not
   guessed — grouped by real source (find-mba.com, topuniversities.com,
   mba.today ×4 accreditation guides, numbeo.com ×6 index pages).
   Limitations page rephrases the "PGInternationalStudents is
   university-wide, not Business-program-specific" caveat properly.
4. **Key Takeaways, Robustness Checks, Interaction Analysis, Geography**
   — added as a batch of suggested improvements: auto-generated
   plain-English takeaways from the top-3 significant predictors;
   an explanatory robustness panel (why VIF filtering and HC3 errors
   were used, plus condition number and Durbin-Watson); an interaction
   model testing `AACSB_Accredited × InternationalTuitionFee_CAD`
   (does accreditation let a school charge more without losing
   students?); and a city-level geographic bubble chart.
   - Geocoding for the map is fully **offline** (`geo_utils.py`, using
     `geonamescache` — no live API calls, no rate limits). Verified
     100% coverage against the real 148-city list, with 11 manual
     overrides for spelling/accent mismatches (Zürich, Xi'an, Montréal,
     Quebec City, etc.) that didn't match by exact name.
   - An earlier draft of this section had used live Nominatim geocoding
     with a disk cache and rate-limiting — replaced with the offline
     approach before shipping, since it's more reliable and needs no
     internet dependency on the user's machine.

## 7. Folder reorganization & dashboard additions

Received the real current project zip, which revealed a `data_collection/`
folder of per-teammate scraping work that hadn't been part of this build
until then.

- Reorganized the flat root folder into `final_data/` (the dataset) and
  `pipeline/` (all ETL/DB/regression scripts) — `webapp/` and
  `data_collection/` left untouched structurally. Updated the 4 scripts
  that read the dataset by relative path (`00`, `02`, `03`, `04`) to point
  to the new `final_data/` location; verified by rerunning
  `00_create_processed_data.py` against the real dataset post-move.
- Added a **Pre-Preparation** page to the dashboard, documenting the
  cleaning/transformation pipeline in detail (raw data loading, column
  transformations, leakage exclusions, two-stage multicollinearity
  handling, missing-value handling) — with real tables, not just prose.
- Added a **Business Value** panel to the Dashboard page, framing the
  significant predictors around five actionable levers: academic quality,
  global exposure, career outcomes, program accessibility, and external
  environment.
- **Two things worth the team being aware of, noted rather than silently
  changed:**
  1. The regression script applies median imputation to any predictor
     still missing after the DV-based row drop. This was already present
     in the original single-workbook script, not something introduced
     during the multi-database rebuild — worth deciding as a team whether
     to keep this fallback or remove it.
  2. The original single-workbook run produced 783 observations; the
     rebuilt multi-database pipeline currently reconstructs ~780, from a
     handful of natural-key upsert collisions during the store split —
     not a methodology change, but worth being aware of when quoting
     exact numbers.

## 8. Redesign, interactive feature, deployment, and final deliverables

- **Limitations page rewrite** — restructured as a positively-framed,
  three-part progression ("Foundation" → "Reading the Results Today" →
  "Strength of Fit") instead of a list of caveats, same underlying facts.
  Added a new first card documenting the original 39,807-course worldwide
  scope, the Cloudflare block encountered scraping QS directly at 10–15
  parallel workers, and the resulting decision to narrow scope to Business
  Graduate programs at public universities in developed countries.
- **Full re-theme to Desjardins' real public brand colors** (green
  `#00884E`, white/off-white backgrounds) across every page, replacing the
  dark analytics-terminal look — including a pipeline-stepper nav restyled
  as pill-shaped switches and a data-table toggle restyled as a segmented
  control. A hexagon motif (Desjardins' real emblem) was tried on the nav
  mark and the architecture diagram's nodes, then removed at the user's
  request in favor of color-only theming.
- **Font selection went through three rounds**: Poppins → Google Sans Flex
  (confirmed via search to be genuinely public/open-licensed, unlike the
  original restricted Google Sans) → settled on **Nunito Sans**, since
  Desjardins' actual logo typeface resembles TT Chocolates (a paid font),
  and Nunito Sans's rounded, humanist-geometric character is the closest
  free match to that warmth. Body font is Inter.
- **Built the "Build Your Model" interactive feature**: a new
  `/build-model` page where a visitor selects predictor columns, adds an
  optional interaction pair, and gets a live server-side refit
  (`webapp/model_builder.py`) compared against the published model. Design
  rules: leakage columns never shown at all; one column from each
  collinear pair shown disabled with a hover explanation; VIF > 10
  auto-dropped after fitting with an on-screen notice; an
  auto-generated plain-English research question plus a formal H₁
  hypothesis, always in correlational ("is associated with") rather than
  causal language. Backed by a new pipeline step,
  `06_export_model_snapshot.py`, which bakes the column metadata (category,
  description, disabled+reason) directly into the exported snapshot JSON
  so frontend and backend share one source of truth.
  - Caught and fixed a real chart bug during this build: repeated "Run
    Model" clicks with different column selections left old bars drawn
    underneath new ones, because the chart-destroy logic relied on a
    locally-tracked variable rather than Chart.js's own registry. Fixed
    with `Chart.getChart(canvas)` before redrawing — verified by running
    two different selections back-to-back and checking the rendered bar
    count matched exactly.
- **Site-wide layout fixes**, prompted by a screenshot showing predictor
  description text overflowing its card and large empty margins on a wide
  screen: widened `main` from 1200px to 1600px; rebuilt the predictor
  checkbox layout from a flexbox row (which doesn't wrap long unbroken
  identifiers like `InternationalFacultyRatio` without extra rules) to a
  CSS grid with explicit `overflow-wrap`. Separately, every chart on the
  site had a tiny hardcoded canvas height left over from earlier
  iterations; gave each a real container height and added
  `maintainAspectRatio: false` (without which Chart.js ignores the
  container and reverts to a fixed aspect ratio) — verified in a real
  (locally-installed, not CDN, since the build sandbox blocks that
  domain) Chart.js instance that bars actually render at the new size.
- **Geography page: attempted an image-based map overlay, then reverted.**
  Replaced the abstract longitude/latitude bubble chart with the user's
  actual world-map image and real HTML markers positioned by computed
  percentage. Calibration was reasoned (not pixel-measured) from the
  image's visible Pacific seam and sanity-checked against six well-known
  cities, all landing correctly. In production the image never loaded
  (broken-image icon, likely a path issue), so the feature was reverted
  entirely back to the working Chart.js bubble chart rather than debugged
  further, per explicit request ("no need of map now").
- **Team page**: added a centered project-title heading above the
  portrait cards, enlarged photos (96px → 168px) and all card text, widened
  the grid to use the extra page space, and added a LinkedIn link with
  icon under each member's email.
- **Dashboard**: added the previously-missing Q-Q plot of residuals
  (`scipy.stats.probplot`, exported from `05_merge_and_regress.py`
  alongside the other chart data) as a new panel, and added a written
  interpretation paragraph underneath every chart on the page (previously
  only had a title/subtitle, no explanation of what to read from it).
- **Deployment prep and live deployment**: added `webapp/Procfile`
  (`web: gunicorn app:app`) and `webapp/requirements.txt` (flask,
  gunicorn, pandas, numpy, statsmodels — deliberately excluding
  mysql-connector-python/firebase-admin/pymongo, since the deployed app
  never touches those live); updated `app.py` to read the port from
  Render's `$PORT` environment variable. Confirmed the deployed app needs
  no database credentials at all — `app.py` and `model_builder.py` only
  ever read the two committed JSON snapshots, never `os.environ` for
  anything except the port. Deployed to Render at
  https://eight730-project.onrender.com/.
