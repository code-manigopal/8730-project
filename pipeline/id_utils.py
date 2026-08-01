"""
id_utils.py
-----------
Deterministic ID generation shared across the MySQL, Firestore, and MongoDB
loaders. Using a slug of the natural key (instead of an auto-increment or a
random ID) means each store can be loaded independently, in any order, and
still agree on the same UniversityID / CityID for the same real-world entity.
"""

import re
import unicodedata


def _slugify(text: str) -> str:
    text = str(text or "").strip()
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def university_id(university_name: str) -> str:
    return f"univ_{_slugify(university_name)}"


def city_id(country: str, city: str) -> str:
    return f"city_{_slugify(country)}_{_slugify(city)}"
