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


def scrape_numbeo_cost_of_living_data(driver, output_csv_path):
    """
    Scrapes cost of living data from Numbeo for years 2024, 2025, and 2026.
    
    Parameters:
    -----------
    driver : selenium.webdriver
        Pre-configured Selenium WebDriver instance
    output_csv_path : str
        Path to the output CSV file
    
    Returns:
    --------
    None
        Writes data to CSV file with columns: Country, City, and all indices for each year
    """
    
    # URLs mapping: year label -> actual URL
    year_urls = {
        '2024': 'https://www.numbeo.com/cost-of-living/rankings.jsp?title=2024',
        '2025': 'https://www.numbeo.com/cost-of-living/rankings.jsp?title=2025',
        '2026': 'https://www.numbeo.com/cost-of-living/rankings.jsp?title=2026'
    }
    
    # Dictionary to store all data: key = "Country|||City", value = dict of year data
    all_col_data = {}
    
    print("\n" + "="*80)
    print("Starting Numbeo Cost of Living Data Scraping")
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
                    
                    # Cost of Living table has 8 columns:
                    # 0: Rank
                    # 1: City, Country
                    # 2: Cost of Living Index
                    # 3: Rent Index
                    # 4: Cost of Living Plus Rent Index
                    # 5: Groceries Index
                    # 6: Restaurant Price Index
                    # 7: Local Purchasing Power Index
                    
                    if len(cells) >= 8:
                        # Extract rank (first column)
                        rank = cells[0].text.strip()
                        
                        # Extract city and country (second column)
                        # Format is "City, Country" - split on the last comma
                        city_country = cells[1].text.strip()
                        
                        # Extract all indices
                        cost_of_living_index = cells[2].text.strip()
                        rent_index = cells[3].text.strip()
                        cost_of_living_plus_rent_index = cells[4].text.strip()
                        groceries_index = cells[5].text.strip()
                        restaurant_price_index = cells[6].text.strip()
                        local_purchasing_power_index = cells[7].text.strip()
                        
                        # Parse city and country using comma as delimiter
                        if ',' in city_country:
                            # Split on the last comma to handle cities with commas in their names
                            parts = city_country.rsplit(',', 1)  # Split from right, only once
                            city = parts[0].strip()
                            country = parts[1].strip() if len(parts) > 1 else ''
                        else:
                            # If no comma, treat entire text as city with no country
                            city = city_country
                            country = ''
                        
                        # Create unique key for this city-country combination
                        key = f"{country}|||{city}"
                        
                        # Initialize entry if it doesn't exist
                        if key not in all_col_data:
                            all_col_data[key] = {
                                'Country': country,
                                'City': city,
                                'Rank2024': '',
                                'CostOfLivingIndex2024': '',
                                'RentIndex2024': '',
                                'CostOfLivingPlusRentIndex2024': '',
                                'GroceriesIndex2024': '',
                                'RestaurantPriceIndex2024': '',
                                'LocalPurchasingPowerIndex2024': '',
                                'Rank2025': '',
                                'CostOfLivingIndex2025': '',
                                'RentIndex2025': '',
                                'CostOfLivingPlusRentIndex2025': '',
                                'GroceriesIndex2025': '',
                                'RestaurantPriceIndex2025': '',
                                'LocalPurchasingPowerIndex2025': '',
                                'Rank2026': '',
                                'CostOfLivingIndex2026': '',
                                'RentIndex2026': '',
                                'CostOfLivingPlusRentIndex2026': '',
                                'GroceriesIndex2026': '',
                                'RestaurantPriceIndex2026': '',
                                'LocalPurchasingPowerIndex2026': ''
                            }
                        
                        # Update with current year's data
                        all_col_data[key][f'Rank{year_label}'] = rank
                        all_col_data[key][f'CostOfLivingIndex{year_label}'] = cost_of_living_index
                        all_col_data[key][f'RentIndex{year_label}'] = rent_index
                        all_col_data[key][f'CostOfLivingPlusRentIndex{year_label}'] = cost_of_living_plus_rent_index
                        all_col_data[key][f'GroceriesIndex{year_label}'] = groceries_index
                        all_col_data[key][f'RestaurantPriceIndex{year_label}'] = restaurant_price_index
                        all_col_data[key][f'LocalPurchasingPowerIndex{year_label}'] = local_purchasing_power_index
                        
                        if row_idx % 100 == 0:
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
        if year_label != '2026':  # Don't sleep after the last request
            print("Waiting 3 seconds before next request...")
            time.sleep(3)
    
    # Write all data to CSV
    print("\n" + "="*80)
    print(f"Writing data to {output_csv_path}...")
    print("="*80)
    
    fieldnames = [
        'Country', 'City',
        'Rank2024', 'CostOfLivingIndex2024', 'RentIndex2024', 
        'CostOfLivingPlusRentIndex2024', 'GroceriesIndex2024', 
        'RestaurantPriceIndex2024', 'LocalPurchasingPowerIndex2024',
        'Rank2025', 'CostOfLivingIndex2025', 'RentIndex2025', 
        'CostOfLivingPlusRentIndex2025', 'GroceriesIndex2025', 
        'RestaurantPriceIndex2025', 'LocalPurchasingPowerIndex2025',
        'Rank2026', 'CostOfLivingIndex2026', 'RentIndex2026', 
        'CostOfLivingPlusRentIndex2026', 'GroceriesIndex2026', 
        'RestaurantPriceIndex2026', 'LocalPurchasingPowerIndex2026'
    ]
    
    try:
        with open(output_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            # Sort by country and city for better readability
            sorted_data = sorted(
                all_col_data.values(), 
                key=lambda x: (x['Country'], x['City'])
            )
            
            for entry in sorted_data:
                writer.writerow(entry)
        
        print(f"✓ Successfully wrote {len(all_col_data)} entries to CSV file")
        print(f"✓ Output saved to: {output_csv_path}")
        
    except Exception as e:
        print(f"✗ Error writing to CSV: {str(e)}")
        raise


def main():
    """Main function to execute the scraping process"""
    print("\n" + "="*80)
    print("Numbeo Cost of Living Scraper")
    print("="*80)
    
    output_file = 'numbeo_cost_of_living_2024_2026.csv'
    driver = create_driver()
    
    try:
        scrape_numbeo_cost_of_living_data(driver, output_file)
        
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