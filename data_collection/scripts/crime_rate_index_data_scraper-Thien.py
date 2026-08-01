import time
import csv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException
)
from webdriver_manager.chrome import ChromeDriverManager


def focus_until_element_available(driver, locator, timeout=300, poll_frequency=1):
    """
    Tries to locate and focus on a web element until timeout.
    Retries every second (default) to handle slow internet / JS rendering.
    """
    end_time = time.time() + timeout
    last_exception = None

    while time.time() < end_time:
        try:
            element = driver.find_element(*locator)

            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});",
                element
            )

            ActionChains(driver).move_to_element(element).perform()
            return element

        except (NoSuchElementException, StaleElementReferenceException) as e:
            last_exception = e
            time.sleep(poll_frequency)

    raise TimeoutException(
        f"Element {locator} not found even after {timeout} seconds"
    ) from last_exception


def create_driver():
    """Create and configure Chrome WebDriver"""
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


def scrape_numbeo_crime_data(driver, output_csv_path):
    """
    Scrapes crime index data from Numbeo for years 2024, 2025, and 2026.
    
    Parameters:
    -----------
    driver : selenium.webdriver
        Pre-configured Selenium WebDriver instance
    output_csv_path : str
        Path to the output CSV file
    
    Returns:
    --------
    None
        Writes data to CSV file with columns: Country, City, Rank2023, CrimeRateIndex2023,
        Rank2024, CrimeRateIndex2024, Rank2025, CrimeRateIndex2025
    """
    
    # URLs mapping: year label -> actual URL (URLs represent end of year data)
    year_urls = {
        '2023': 'https://www.numbeo.com/crime/rankings.jsp?title=2024',
        '2024': 'https://www.numbeo.com/crime/rankings.jsp?title=2025',
        '2025': 'https://www.numbeo.com/crime/rankings.jsp?title=2026'
    }
    
    # Dictionary to store all data: key = "Country,City", value = dict of year data
    all_crime_data = {}
    
    print("\n" + "="*80)
    print("Starting Numbeo Crime Data Scraping")
    print("="*80)
    
    # Scrape data for each year
    for year_label, url in year_urls.items():
        print(f"\n{'#'*80}")
        print(f"Scraping data for year {year_label}...")
        print(f"URL: {url}")
        print(f"{'#'*80}")
        
        try:
            driver.get(url)
            
            # Wait for the table to load (table ID is "t2")
            wait = WebDriverWait(driver, 15)
            table = wait.until(
                EC.presence_of_element_located((By.ID, "t2"))
            )
            
            print(f"Table loaded successfully for year {year_label}")
            
            # Find all rows in the table body
            rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")
            print(f"Found {len(rows)} rows in the table")
            
            for row_idx, row in enumerate(rows, start=1):
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    
                    if len(cells) >= 3:
                        # Extract rank (first column)
                        rank = cells[0].text.strip()
                        
                        # Extract city and country (second column)
                        # Format is "City, Country" - we need to split on the comma
                        city_country = cells[1].text.strip()
                        
                        # Extract crime index (third column)
                        crime_index = cells[2].text.strip()
                        
                        # Parse city and country using comma as delimiter
                        if ',' in city_country:
                            # Split on the last comma to handle cities with commas in their names
                            # (e.g., "Hong Kong, Hong Kong (China)")
                            parts = city_country.rsplit(',', 1)  # Split from right, only once
                            city = parts[0].strip()
                            country = parts[1].strip() if len(parts) > 1 else ''
                        else:
                            # If no comma, treat entire text as city with no country
                            city = city_country
                            country = ''
                        
                        # Create unique key for this city-country combination
                        key = f"{country}|||{city}"  # Using ||| as separator to avoid conflicts
                        
                        # Initialize entry if it doesn't exist
                        if key not in all_crime_data:
                            all_crime_data[key] = {
                                'Country': country,
                                'City': city,
                                'Rank2023': '',
                                'CrimeRateIndex2023': '',
                                'Rank2024': '',
                                'CrimeRateIndex2024': '',
                                'Rank2025': '',
                                'CrimeRateIndex2025': ''
                            }
                        
                        # Update with current year's data
                        all_crime_data[key][f'Rank{year_label}'] = rank
                        all_crime_data[key][f'CrimeRateIndex{year_label}'] = crime_index
                        
                        if row_idx % 50 == 0:
                            print(f"  Processed {row_idx}/{len(rows)} rows...")
                        
                except Exception as e:
                    print(f"  ✗ Error processing row {row_idx}: {str(e)}")
                    continue
            
            print(f"✓ Successfully scraped {len(rows)} entries for year {year_label}")
            
        except TimeoutException:
            print(f"✗ Timeout: Could not load page for year {year_label}")
            continue
        except Exception as e:
            print(f"✗ Error loading page for year {year_label}: {str(e)}")
            continue
        
        # Small delay between requests to be respectful to the server
        if year_label != '2025':  # Don't sleep after the last request
            print("Waiting 3 seconds before next request...")
            time.sleep(3)
    
    # Write all data to CSV
    print("\n" + "="*80)
    print(f"Writing data to {output_csv_path}...")
    print("="*80)
    
    fieldnames = [
        'Country', 'City',
        'Rank2023', 'CrimeRateIndex2023',
        'Rank2024', 'CrimeRateIndex2024',
        'Rank2025', 'CrimeRateIndex2025'
    ]
    
    try:
        with open(output_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            # Sort by country and city for better readability
            sorted_data = sorted(
                all_crime_data.values(), 
                key=lambda x: (x['Country'], x['City'])
            )
            
            for entry in sorted_data:
                writer.writerow(entry)
        
        print(f"✓ Successfully wrote {len(all_crime_data)} entries to CSV file")
        print(f"✓ Output saved to: {output_csv_path}")
        
    except Exception as e:
        print(f"✗ Error writing to CSV: {str(e)}")
        raise


def main():
    """Main function to execute the scraping process"""
    print("\n" + "="*80)
    print("Numbeo Crime Index Scraper")
    print("="*80)
    
    output_file = 'numbeo_crime_index_2023_2025.csv'
    driver = create_driver()
    
    try:
        scrape_numbeo_crime_data(driver, output_file)
        
        print("\n" + "="*80)
        print("Scraping completed successfully!")
        print("="*80)
        
    except Exception as e:
        print(f"\n✗ Fatal error: {str(e)}")
        raise
        
    finally:
        driver.quit()
        print("\nBrowser closed.")


if __name__ == "__main__":
    main()