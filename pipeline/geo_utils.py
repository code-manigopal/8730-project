"""
geo_utils.py
------------
Resolves (Country, City) -> (lat, lon) using geonamescache (bundled,
offline city database — no network calls, no API key). Falls back to a
small manual override table for the ~7% of cities that don't match by
name (accented spellings, alternate names, typos in the source data).
"""

import geonamescache

_gc = geonamescache.GeonamesCache()
_cities = _gc.get_cities()
_countries = _gc.get_countries()

# Country name (as it appears in Raw_Data) -> ISO 3166-1 alpha-2 code,
# for the handful that don't match geonamescache's country name field directly.
_COUNTRY_NAME_OVERRIDES = {
    "United States of America": "US",
    "South Korea": "KR",
    "Russia": "RU",
}

_name_index = {}
for _cid, _c in _cities.items():
    _name_index.setdefault(_c["name"].lower(), []).append(_c)

# Manual overrides for cities geonamescache doesn't match by exact name
# (accents, alternate spellings, or source-data typos). Verified once
# against the actual 148-city list in this dataset.
_MANUAL_OVERRIDES = {
    ("canada", "montreal"):        (45.5017, -73.5673),
    ("south korea", "yongin"):     (37.2411, 127.1776),
    ("canada", "quebec city"):     (46.8139, -71.2080),
    ("united states of america", "east lancing"): (42.7370, -84.4839),  # East Lansing, MI
    ("south africa", "makhanda"):  (-33.3106, 26.5341),
    ("australia", "lismore"):      (-28.8135, 153.2764),
    ("united states of america", "stony brook"):  (40.9128, -73.1406),
    ("united arab emirates", "al ain"): (24.2075, 55.7447),
    ("switzerland", "st. gallen"): (47.4245, 9.3767),
    ("switzerland", "zurich"):     (47.3769, 8.5417),
    ("china", "xi'an"):            (34.3416, 108.9398),
}


def _country_iso2(country_name: str):
    if country_name in _COUNTRY_NAME_OVERRIDES:
        return _COUNTRY_NAME_OVERRIDES[country_name]
    for code, c in _countries.items():
        if c["name"].lower() == str(country_name).lower():
            return code
    return None


def get_city_coords(country: str, city: str):
    """Returns (lat, lon) or None if no match found."""
    key = (str(country).lower().strip(), str(city).lower().strip())
    if key in _MANUAL_OVERRIDES:
        return _MANUAL_OVERRIDES[key]

    candidates = _name_index.get(str(city).lower().strip())
    if not candidates:
        return None

    iso2 = _country_iso2(country)
    if iso2:
        for c in candidates:
            if c.get("countrycode") == iso2:
                return (float(c["latitude"]), float(c["longitude"]))

    # No country match — fall back to the largest same-named city worldwide
    best = max(candidates, key=lambda c: c.get("population", 0))
    return (float(best["latitude"]), float(best["longitude"]))
