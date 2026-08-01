"""
03_load_cities_mongodb.py
--------------------------
Reads the 'Processed_Data' sheet, dedupes down to one row per (Country, City)
(city-index columns repeat once per course/university today), and writes
each as a document into MongoDB Atlas collection 'Cities'.

Prereqs:
    pip install pymongo pandas openpyxl python-dotenv --break-system-packages

    MongoDB Atlas -> Cluster0 -> Connect -> Drivers -> copy the
    "mongodb+srv://..." connection string -> copy .env.example to .env
    -> set MONGODB_ATLAS_URI (with your real username/password) and
    MONGODB_DB_NAME=university_enrolment_db. .env is gitignored.

Usage:
    python 03_load_cities_mongodb.py
"""

from pathlib import Path
import os
import pandas as pd
from pymongo import MongoClient, UpdateOne
from dotenv import load_dotenv

from id_utils import city_id

load_dotenv()

DATA_PATH = Path(__file__).parent.parent / "final_data" / "UniversitiesAndCityIndexes_Dataset.xlsx"
PROCESSED_SHEET = "Processed_Data"

MONGODB_URI = os.environ["MONGODB_ATLAS_URI"]
MONGODB_DB_NAME = os.environ["MONGODB_DB_NAME"]

# Processed_Data column -> Mongo field name (drop spaces, keep the year suffix)
CITY_FIELD_MAP = {
    "ClimateIndex2023":    "climate_index_2023",
    "ClimateIndex2024":    "climate_index_2024",
    "ClimateIndex2025":    "climate_index_2025",
    "CrimeRateIndex2023":  "crime_rate_index_2023",
    "CrimeRateIndex2024":  "crime_rate_index_2024",
    "CrimeRateIndex2025":  "crime_rate_index_2025",
    "CostofLivingIndex2023": "cost_of_living_index_2023",
    "CostofLivingIndex2024": "cost_of_living_index_2024",
    "CostofLivingIndex2025": "cost_of_living_index_2025",
    "RentIndex2023":       "rent_index_2023",
    "RentIndex2024":       "rent_index_2024",
    "RentIndex2025":       "rent_index_2025",
    "GroceriesIndex2023":  "groceries_index_2023",
    "GroceriesIndex2024":  "groceries_index_2024",
    "GroceriesIndex2025":  "groceries_index_2025",
    "HealthCareIndex2023": "healthcare_index_2023",
    "HealthCareIndex2024": "healthcare_index_2024",
    "HealthCareIndex2025": "healthcare_index_2025",
    "PollutionIndex2023":  "pollution_index_2023",
    "PollutionIndex2024":  "pollution_index_2024",
    "PollutionIndex2025":  "pollution_index_2025",
}


def main():
    print(f"Reading: {DATA_PATH} [{PROCESSED_SHEET}]")
    df = pd.read_excel(DATA_PATH, sheet_name=PROCESSED_SHEET)

    city_cols = ["Country", "City"] + list(CITY_FIELD_MAP)
    city_df = df[city_cols].drop_duplicates(subset=["Country", "City"], keep="first")

    print(f"Cities to load: {len(city_df)} (from {len(df)} course rows)")

    client = MongoClient(MONGODB_URI)
    db = client[MONGODB_DB_NAME]
    collection = db["Cities"]
    collection.create_index([("country", 1), ("city", 1)], unique=True)

    operations = []
    for _, row in city_df.iterrows():
        cid = city_id(row["Country"], row["City"])

        doc = {
            "_id": cid,
            "country": row["Country"],
            "city": row["City"],
        }
        for src_col, field_name in CITY_FIELD_MAP.items():
            val = row[src_col]
            doc[field_name] = None if pd.isna(val) else val

        operations.append(
            UpdateOne({"_id": cid}, {"$set": doc}, upsert=True)
        )

    if operations:
        result = collection.bulk_write(operations)
        print(f"Done. Upserted {result.upserted_count} new, "
              f"modified {result.modified_count} existing documents "
              f"in MongoDB collection 'Cities'.")

    client.close()


if __name__ == "__main__":
    main()
