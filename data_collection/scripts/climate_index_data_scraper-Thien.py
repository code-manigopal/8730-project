import time
import csv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager


def create_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    return webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )


def scrape_numbeo_climate_data(driver, output_csv_path):
    """
    Scrapes Numbeo Climate Index data and merges into ONE CSV.

    Mapping:
    title=2024 → 2023 data
    title=2025 → 2024 data
    title=2026 → 2025 data
    """

    year_urls = {
        "2023": "https://www.numbeo.com/quality-of-life/rankings.jsp?title=2024&displayColumn=8",
        "2024": "https://www.numbeo.com/quality-of-life/rankings.jsp?title=2025&displayColumn=8",
        "2025": "https://www.numbeo.com/quality-of-life/rankings.jsp?title=2026&displayColumn=8",
    }

    all_climate_data = {}

    print("\n" + "=" * 80)
    print("Starting Numbeo Climate Index Scraping")
    print("=" * 80)

    for year_label, url in year_urls.items():
        print(f"\nScraping data for year {year_label}")
        print(f"URL: {url}")

        try:
            driver.get(url)
            wait = WebDriverWait(driver, 20)
            table = wait.until(
                EC.presence_of_element_located((By.ID, "t2"))
            )

            rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")
            print(f"Found {len(rows)} rows")

            for row_idx, row in enumerate(rows, start=1):
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) < 3:
                        continue

                    rank = cells[0].text.strip()
                    city_country = cells[1].text.strip()
                    climate_index = cells[2].text.strip()

                    # SAME delimiter logic as all other scrapers
                    if "," in city_country:
                        parts = city_country.rsplit(",", 1)
                        city = parts[0].strip()
                        country = parts[1].strip()
                    else:
                        city = city_country
                        country = ""

                    key = f"{country}|||{city}"

                    if key not in all_climate_data:
                        all_climate_data[key] = {
                            "Country": country,
                            "City": city,
                            "Rank2023": "",
                            "ClimateIndex2023": "",
                            "Rank2024": "",
                            "ClimateIndex2024": "",
                            "Rank2025": "",
                            "ClimateIndex2025": "",
                        }

                    all_climate_data[key][f"Rank{year_label}"] = rank
                    all_climate_data[key][f"ClimateIndex{year_label}"] = climate_index

                    if row_idx % 50 == 0:
                        print(f"  Processed {row_idx}/{len(rows)} rows")

                except Exception as e:
                    print(f"  ✗ Error on row {row_idx}: {e}")

            print(f"✓ Finished year {year_label}")

        except TimeoutException:
            print(f"✗ Timeout loading page for {year_label}")

        time.sleep(3)

    print("\nWriting merged CSV file...")

    fieldnames = [
        "Country", "City",
        "Rank2023", "ClimateIndex2023",
        "Rank2024", "ClimateIndex2024",
        "Rank2025", "ClimateIndex2025",
    ]

    with open(output_csv_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for entry in sorted(
            all_climate_data.values(),
            key=lambda x: (x["Country"], x["City"])
        ):
            writer.writerow(entry)

    print(f"✓ CSV written successfully: {output_csv_path}")


def main():
    driver = create_driver()
    output_file = "numbeo_climate_index_2023_2025.csv"

    try:
        scrape_numbeo_climate_data(driver, output_file)
    finally:
        driver.quit()
        print("\nBrowser closed.")


if __name__ == "__main__":
    main()
