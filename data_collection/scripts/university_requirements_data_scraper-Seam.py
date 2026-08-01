import time
import csv
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# --------------------------------------------------
# CONFIGURATION: Full List of Universities
# --------------------------------------------------
UNIVERSITY_LIST = [
    ("York University", "https://www.topuniversities.com/universities/york-university"),
    ("University of Toronto", "https://www.topuniversities.com/universities/university-toronto"),
    ("University of British Columbia (UBC)", "https://www.topuniversities.com/universities/university-british-columbia"),
    ("Concordia University", "https://www.topuniversities.com/universities/concordia-university"),
    ("McGill University", "https://www.topuniversities.com/universities/mcgill-university"),
    ("University of Alberta", "https://www.topuniversities.com/universities/university-alberta"),
    ("Queen's University", "https://www.topuniversities.com/universities/queens-university-kingston"),
    ("University of Calgary", "https://www.topuniversities.com/universities/university-calgary"),
    ("Western University", "https://www.topuniversities.com/universities/western-university"),
    ("University of Ottawa", "https://www.topuniversities.com/universities/university-ottawa"),
    ("Simon Fraser University", "https://www.topuniversities.com/universities/simon-fraser-university"),
    ("McMaster University", "https://www.topuniversities.com/universities/mcmaster-university"),
    ("Université Laval", "https://www.topuniversities.com/universities/universite-laval"),
    ("University of Manitoba", "https://www.topuniversities.com/universities/university-manitoba"),
    ("University of Victoria", "https://www.topuniversities.com/universities/university-victoria-uvic"),
    ("University of New Brunswick", "https://www.topuniversities.com/universities/university-new-brunswick"),
    ("Dalhousie University", "https://www.topuniversities.com/universities/dalhousie-university"),
    ("University of Windsor", "https://www.topuniversities.com/universities/university-windsor"),
    ("University of Saskatchewan", "https://www.topuniversities.com/universities/university-saskatchewan"),
    ("The University of Manchester", "https://www.topuniversities.com/universities/university-manchester"),
    ("University of Oxford", "https://www.topuniversities.com/universities/university-oxford"),
    ("University of Warwick", "https://www.topuniversities.com/universities/university-warwick"),
    ("University of Strathclyde", "https://www.topuniversities.com/universities/university-strathclyde"),
    ("University College London (UCL)", "https://www.topuniversities.com/universities/ucl"),
    ("University of Cambridge", "https://www.topuniversities.com/universities/university-cambridge"),
    ("University of Edinburgh", "https://www.topuniversities.com/universities/university-edinburgh"),
    ("LSE", "https://www.topuniversities.com/universities/london-school-economics-political-science-lse"),
    ("University of Glasgow", "https://www.topuniversities.com/universities/university-glasgow"),
    ("University of Leeds", "https://www.topuniversities.com/universities/university-leeds"),
    ("King's College London (KCL)", "https://www.topuniversities.com/universities/kings-college-london"),
    ("University of Southampton", "https://www.topuniversities.com/universities/university-southampton"),
    ("Friedrich Schiller Universität Jena", "https://www.uni-jena.de/en/international"),
    ("Universität Hamburg", "https://www.topuniversities.com/universities/universitat-hamburg"),
    ("Universität Potsdam", "https://www.topuniversities.com/universities/universitat-potsdam"),
    ("Aachen University (RWTH)", "https://www.topuniversities.com/universities/rwth-aachen-university"),
    ("TU Berlin", "https://www.topuniversities.com/universities/technische-universitat-berlin-tu-berlin"),
    ("Albert-Ludwigs-Universität Freiburg", "https://www.topuniversities.com/universities/albert-ludwigs-universitaet-freiburg"),
    ("Université Paris Dauphine", "https://www.topuniversities.com/universities/universite-paris-dauphine-psl"),
    ("EPFL", "https://www.topuniversities.com/universities/ecole-polytechnique-federale-de-lausanne-epfl"),
    ("University of Geneva", "https://www.topuniversities.com/universities/university-geneva"),
    ("Université de Lausanne", "https://www.topuniversities.com/universities/universite-de-lausanne"),
    ("University of St. Gallen", "https://www.topuniversities.com/universities/university-st-gallen-hsg"),
    ("Università della Svizzera italiana (USI)", "https://www.topuniversities.com/universities/universita-della-svizzera-italiana-usi"),
    ("Zurich University of Applied Sciences", "https://www.zhaw.ch/en/university/"),
    ("Universität Zürich", "https://www.topuniversities.com/universities/university-zurich"),
    ("Università di Pisa", "https://www.topuniversities.com/universities/university-pisa"),
    ("Università degli Studi di Torino", "https://www.topuniversities.com/universities/university-turin"),
    ("Maastricht University", "https://www.topuniversities.com/universities/maastricht-university"),
    ("Erasmus University Rotterdam", "https://www.topuniversities.com/universities/erasmus-university-rotterdam"),
    ("Saxion University of Applied Sciences", "https://www.saxion.edu/programmes"),
    ("Universiteit van Amsterdam", "https://www.topuniversities.com/universities/university-amsterdam"),
    ("Universitat de Barcelona", "https://www.topuniversities.com/universities/university-barcelona"),
    ("Universidad Politécnica de Madrid", "https://www.topuniversities.com/universities/universidad-politecnica-de-madrid-upm"),
    ("Universidad Carlos III de Madrid", "https://www.topuniversities.com/universities/universidad-carlos-iii-de-madrid-uc3m"),
    ("University of Valencia", "https://www.topuniversities.com/universities/universitat-de-valencia"),
    ("UOC Universitat Oberta de Catalunya", "https://www.uoc.edu/en/study/requirements"),
    ("Brno University of Technology", "https://www.topuniversities.com/universities/brno-university-technology"),
    ("Kazan Federal University", "https://www.topuniversities.com/universities/kazan-volga-region-federal-university"),
    ("Lomonosov Moscow State University", "https://www.topuniversities.com/universities/lomonosov-moscow-state-university"),
    ("Plekhanov Russian University of Economics", "https://www.topuniversities.com/universities/plekhanov-russian-university-economics"),
    ("St. Petersburg University", "https://www.topuniversities.com/universities/saint-petersburg-university"),
    ("Warsaw School of Economics", "https://www.topuniversities.com/universities/sgh-warsaw-school-economics"),
    ("University of Warsaw", "https://www.topuniversities.com/universities/university-warsaw"),
    ("Chonnam National University", "https://www.topuniversities.com/universities/chonnam-national-university"),
    ("Chungnam National University", "https://www.topuniversities.com/universities/chungnam-national-university"),
    ("Inha University", "https://www.topuniversities.com/universities/inha-university"),
    ("KAIST", "https://www.topuniversities.com/universities/kaist-korea-advanced-institute-science-technology"),
    ("Konkuk University", "https://www.topuniversities.com/universities/konkuk-university"),
    ("Korea University", "https://www.topuniversities.com/universities/korea-university"),
    ("Kyung Hee University", "https://www.topuniversities.com/universities/kyung-hee-university"),
    ("Sejong University", "https://www.topuniversities.com/universities/sejong-university"),
    ("Sungkyunkwan University (SKK)", "https://www.topuniversities.com/universities/sungkyunkwan-university-skku"),
    ("Seoul National University (SNU)", "https://www.topuniversities.com/universities/seoul-national-university"),
    ("Sogang University", "https://www.topuniversities.com/universities/sogang-university"),
    ("Yonsei University", "https://www.topuniversities.com/universities/yonsei-university"),
    ("Beijing Institute of Technology", "https://www.topuniversities.com/universities/beijing-institute-technology"),
    ("Dalian University of Technology", "https://www.topuniversities.com/universities/dalian-university-technology"),
    ("East China University of Science and Technology", "https://www.topuniversities.com/universities/east-china-university-science-technology"),
    ("Fudan University", "https://www.topuniversities.com/universities/fudan-university"),
    ("Harbin Institute of Technology", "https://www.topuniversities.com/universities/harbin-institute-technology"),
    ("Hohai University", "https://www.topuniversities.com/universities/hohai-university"),
    ("Huazhong University of Science & Technology", "https://www.topuniversities.com/universities/huazhong-university-science-technology"),
    ("Jinan University", "https://www.topuniversities.com/universities/jinan-university"),
    ("Nanjing University", "https://www.topuniversities.com/universities/nanjing-university"),
    ("Nankai University", "https://www.topuniversities.com/universities/nankai-university"),
    ("Peking University", "https://www.topuniversities.com/universities/peking-university"),
    ("Shandong University", "https://www.topuniversities.com/universities/shandong-university"),
    ("Shanghai University", "https://www.topuniversities.com/universities/shanghai-university"),
    ("Shanghai University of Finance and Economics", "https://www.topuniversities.com/universities/shanghai-university-finance-economics"),
    ("Shanghai International Studies University", "https://www.topuniversities.com/universities/shanghai-international-studies-university"),
    ("Sun Yat-Sen University", "https://www.topuniversities.com/universities/sun-yat-sen-university"),
    ("Southwest University of Finance and Economics", "https://www.topuniversities.com/universities/southwestern-university-finance-economics"),
    ("Tongji University", "https://www.topuniversities.com/universities/tongji-university"),
    ("Tsinghua University", "https://www.topuniversities.com/universities/tsinghua-university"),
    ("University of Electronic Science & Technology of China", "https://www.topuniversities.com/universities/university-electronic-science-technology-china"),
    ("University of Science and Technology Beijing", "https://www.topuniversities.com/universities/university-science-technology-beijing"),
    ("University of Science and Technology of China", "https://www.topuniversities.com/universities/university-science-technology-china"),
    ("Wuhan University", "https://www.topuniversities.com/universities/wuhan-university"),
    ("Xi'an Jiaotong University", "https://www.topuniversities.com/universities/xian-jiaotong-university"),
    ("Xiamen University", "https://www.topuniversities.com/universities/xiamen-university"),
    ("Zhejiang University", "https://www.topuniversities.com/universities/zhejiang-university"),
    ("Chulalongkorn University", "https://www.topuniversities.com/universities/chulalongkorn-university"),
    ("Nanyang Technological University (NTU)", "https://www.topuniversities.com/universities/nanyang-technological-university-singapore-ntu"),
    ("National University of Singapore", "https://www.topuniversities.com/universities/national-university-singapore-nus"),
    ("Singapore Management University", "https://www.topuniversities.com/universities/singapore-management-university"),
    ("Hitotsubashi University", "https://www.topuniversities.com/universities/hitotsubashi-university"),
    ("Kobe University", "https://www.topuniversities.com/universities/kobe-university"),
    ("Kyoto University", "https://www.topuniversities.com/universities/kyoto-university"),
    ("Kyushu University", "https://www.topuniversities.com/universities/kyushu-university"),
    ("The University of Adelaide", "https://www.topuniversities.com/universities/university-adelaide"),
    ("University of New South Wales (UNSW)", "https://www.topuniversities.com/universities/unsw-sydney"),
    ("Australian National University", "https://www.topuniversities.com/universities/australian-national-university-anu"),
    ("University of Canberra", "https://www.topuniversities.com/universities/university-canberra"),
    ("Charles Darwin University", "https://www.topuniversities.com/universities/charles-darwin-university"),
    ("Charles Sturt University", "https://www.topuniversities.com/universities/charles-sturt-university"),
    ("Central Queensland University", "https://www.topuniversities.com/universities/central-queensland-university-cquniversity-australia"),
    ("Curtin University of Technology", "https://www.topuniversities.com/universities/curtin-university"),
    ("Deakin University", "https://www.topuniversities.com/universities/deakin-university"),
    ("Edith Cowan University", "https://www.topuniversities.com/universities/edith-cowan-university"),
    ("Flinders University", "https://www.topuniversities.com/universities/flinders-university"),
    ("Griffith University", "https://www.topuniversities.com/universities/griffith-university"),
    ("James Cook University", "https://www.topuniversities.com/universities/james-cook-university"),
    ("La Trobe University", "https://www.topuniversities.com/universities/la-trobe-university"),
    ("Monash University", "https://www.topuniversities.com/universities/monash-university"),
    ("Murdoch University", "https://www.topuniversities.com/universities/murdoch-university"),
    ("The University of New England", "https://www.topuniversities.com/universities/university-new-england"),
    ("University of Newcastle", "https://www.topuniversities.com/universities/university-newcastle-australia-uon"),
    ("Queensland University of Technology (QUT)", "https://www.topuniversities.com/universities/queensland-university-technology-qut"),
    ("RMIT University", "https://www.topuniversities.com/universities/rmit-university"),
    ("Southern Cross University", "https://www.topuniversities.com/universities/southern-cross-university"),
    ("Swinburne University of Technology", "https://www.topuniversities.com/universities/swinburne-university-technology"),
    ("University of Tasmania", "https://www.topuniversities.com/universities/university-tasmania"),
    ("University of Sydney", "https://www.topuniversities.com/universities/university-sydney"),
    ("The University of Queensland", "https://www.topuniversities.com/universities/university-queensland"),
    ("University of Southern Queensland", "https://www.topuniversities.com/universities/university-southern-queensland"),
    ("University of Technology Sydney", "https://www.topuniversities.com/universities/university-technology-sydney"),
    ("The University of Western Australia", "https://www.topuniversities.com/universities/university-western-australia"),
    ("Victoria University", "https://www.topuniversities.com/universities/victoria-university"),
    ("Western Sydney University", "https://www.topuniversities.com/universities/western-sydney-university"),
    ("The University of Auckland", "https://www.topuniversities.com/universities/university-auckland"),
    ("Auckland University of Technology (AUT)", "https://www.topuniversities.com/universities/auckland-university-technology-aut"),
    ("University of Canterbury", "https://www.topuniversities.com/universities/university-canterbury"),
    ("Massey University", "https://www.topuniversities.com/universities/massey-university"),
    ("University of Otago", "https://www.topuniversities.com/universities/university-otago"),
    ("Victoria University of Wellington", "https://www.topuniversities.com/universities/victoria-university-wellington"),
    ("University of Waikato", "https://www.topuniversities.com/universities/university-waikato"),
    ("Universidad Autónoma de Nuevo León", "https://www.uanl.mx/en/aspirantes/"),
    ("United Arab Emirates University", "https://www.topuniversities.com/universities/united-arab-emirates-university"),
    ("University of KwaZulu-Natal", "https://www.topuniversities.com/universities/university-kwazulu-natal"),
    ("North-West University", "https://www.topuniversities.com/universities/north-west-university"),
    ("University of Pretoria", "https://www.topuniversities.com/universities/university-pretoria"),
    ("Rhodes University", "https://www.topuniversities.com/universities/rhodes-university"),
    ("University of Cape Town", "https://www.topuniversities.com/universities/university-cape-town"),
    ("University of South Africa", "https://www.unisa.ac.za/sites/corporate/default/Apply-for-admission"),
    ("Stellenbosch University", "https://www.topuniversities.com/universities/stellenbosch-university"),
    ("University of the Witwatersrand", "https://www.topuniversities.com/universities/university-witwatersrand"),
    ("University of California Berkeley", "https://www.topuniversities.com/universities/university-california-berkeley-ucb"),
    ("University of California Davis", "https://www.topuniversities.com/universities/university-california-davis"),
    ("University of California Los Angeles", "https://www.topuniversities.com/universities/university-california-los-angeles-ucla"),
    ("University of California San Diego", "https://www.topuniversities.com/universities/university-california-san-diego-ucsd"),
    ("City University of New York (CUNY)", "https://www.cuny.edu/admissions/undergraduate/apply/"),
    ("University at Albany (SUNY)", "https://www.topuniversities.com/universities/university-albany-suny"),
    ("Binghamton University", "https://www.topuniversities.com/universities/binghamton-university-suny"),
    ("Stony Brook University", "https://www.topuniversities.com/universities/stony-brook-university-state-university-new-york"),
    ("University at Buffalo", "https://www.topuniversities.com/universities/university-buffalo-suny"),
    ("University of Massachusetts Amherst", "https://www.topuniversities.com/universities/university-massachusetts-amherst"),
    ("University of Massachusetts Boston", "https://www.topuniversities.com/universities/university-massachusetts-boston"),
    ("University of Houston", "https://www.topuniversities.com/universities/university-houston"),
    ("University of North Texas", "https://www.topuniversities.com/universities/university-north-texas"),
    ("Texas A&M University", "https://www.topuniversities.com/universities/texas-am-university"),
    ("The University of Texas at Arlington", "https://www.topuniversities.com/universities/university-texas-arlington"),
    ("Texas Tech University", "https://www.topuniversities.com/universities/texas-tech-university"),
    ("University of Texas at Austin", "https://www.topuniversities.com/universities/university-texas-austin"),
    ("The University of Texas at Dallas", "https://www.topuniversities.com/universities/university-texas-dallas"),
    ("University of Illinois at Urbana-Champaign", "https://www.topuniversities.com/universities/university-illinois-urbana-champaign"),
    ("Northern Illinois University", "https://www.topuniversities.com/universities/northern-illinois-university"),
    ("University of Illinois at Chicago", "https://www.topuniversities.com/universities/university-illinois-chicago-uic"),
    ("University of Central Florida", "https://www.topuniversities.com/universities/university-central-florida"),
    ("Florida International University", "https://www.topuniversities.com/universities/florida-international-university"),
    ("University of Florida", "https://www.topuniversities.com/universities/university-florida"),
    ("University of South Florida", "https://www.topuniversities.com/universities/university-south-florida"),
    ("North Carolina State University", "https://www.topuniversities.com/universities/north-carolina-state-university"),
    ("UNC Charlotte", "https://www.topuniversities.com/universities/university-north-carolina-charlotte"),
    ("The University of North Carolina at Chapel Hill", "https://www.topuniversities.com/universities/university-north-carolina-chapel-hill"),
    ("Georgia State University", "https://www.topuniversities.com/universities/georgia-state-university"),
    ("Georgia Institute of Technology", "https://www.topuniversities.com/universities/georgia-institute-technology"),
    ("University of Georgia", "https://www.topuniversities.com/universities/university-georgia"),
    ("University of Michigan", "https://www.topuniversities.com/universities/university-michigan-ann-arbor"),
    ("Michigan State University", "https://www.topuniversities.com/universities/michigan-state-university"),
    ("Penn State", "https://www.topuniversities.com/universities/pennsylvania-state-university"),
    ("University of Pittsburgh", "https://www.topuniversities.com/universities/university-pittsburgh"),
    ("Temple University", "https://www.topuniversities.com/universities/temple-university"),
    ("George Mason University", "https://www.topuniversities.com/universities/georgia-state-university"),
    ("Virginia Commonwealth University", "https://www.topuniversities.com/universities/virginia-commonwealth-university"),
    ("University of Virginia", "https://www.topuniversities.com/universities/university-virginia"),
    ("Virginia Tech", "https://www.topuniversities.com/universities/virginia-polytechnic-institute-state-university"),
    ("College of William & Mary", "https://www.wm.edu/admission/")
]

# --------------------------------------------------
# WebDriver Setup
# --------------------------------------------------
def create_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

# --------------------------------------------------
# Scraper Function
# --------------------------------------------------
def fetch_admission_data(driver, uni_name, url, csv_writer):
    # Skip external websites that don't match our scraping logic
    if "topuniversities.com" not in url:
        print(f"\nSkipping (External Site): {uni_name}")
        csv_writer.writerow([uni_name, "External Site", "", "", "", "", "", ""])
        return

    print(f"\nProcessing: {uni_name}")
    try:
        driver.get(url)
        wait = WebDriverWait(driver, 10)

        # 1. Expand "Admissions" Accordion
        try:
            admissions_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//h2[contains(text(), 'Admissions')]/parent::button | //button[contains(., 'Admissions')]")))
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", admissions_btn)
            time.sleep(1)
            driver.execute_script("arguments[0].click();", admissions_btn)
            time.sleep(2)
        except:
            print("  - 'Admissions' tab not found or already open.")

        # 2. Parse the Admission Container
        try:
            container = driver.find_element(By.XPATH, "//div[contains(@class, 'admission_inner')]")
            sections = container.find_elements(By.XPATH, ".//div[contains(@class, 'univ-section')]")

            if not sections:
                csv_writer.writerow([uni_name, "N/A", "", "", "", "", "", ""])
                return

            for section in sections:
                # Identify Degree
                try:
                    degree_type = section.find_element(By.XPATH, ".//h4[contains(@class, 'univ-section-title')]").text.strip()
                except:
                    continue

                # Initialize scores
                scores = {"GPA": "", "GMAT": "", "IELTS": "", "TOEFL": "", "PTE": "", "DUOLINGO": ""}

                # Extract Entries
                entries = section.find_elements(By.XPATH, ".//div[contains(@class, 'univ-entry')]")
                for entry in entries:
                    try:
                        label = entry.find_element(By.XPATH, ".//label[contains(@class, 'univ-entry-label')]").text.strip().lower()
                        value = entry.find_element(By.XPATH, ".//div[contains(@class, 'univ-entry-value')]").text.strip()

                        if "gpa" in label: scores["GPA"] = value
                        elif "gmat" in label: scores["GMAT"] = value
                        elif "ielts" in label: scores["IELTS"] = value
                        elif "toefl" in label: scores["TOEFL"] = value
                        elif "pte" in label: scores["PTE"] = value
                        elif "duolingo" in label: scores["DUOLINGO"] = value
                    except:
                        continue

                # Write to CSV
                csv_writer.writerow([
                    uni_name,
                    degree_type,
                    scores["GPA"],
                    scores["GMAT"],
                    scores["IELTS"],
                    scores["TOEFL"],
                    scores["PTE"],
                    scores["DUOLINGO"]
                ])
                print(f"  ✓ Extracted {degree_type}")

        except Exception:
            print("  - No admission data structure found.")
            csv_writer.writerow([uni_name, "Data Not Found", "", "", "", "", "", ""])

    except Exception as e:
        print(f"✗ Error scraping {url}: {e}")
        csv_writer.writerow([uni_name, "Error", "", "", "", "", "", ""])

# --------------------------------------------------
# Main Execution
# --------------------------------------------------
def main():
    driver = create_driver()
    output_file = 'university_admission_scores.csv'

    try:
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            csv_writer = csv.writer(csvfile)
            
            # Write Header
            csv_writer.writerow(['UniversityName', 'DegreeType', 'GPA', 'GMAT', 'IELTS', 'TOEFL', 'PTE', 'DUOLINGO'])

            total = len(UNIVERSITY_LIST)
            for i, (name, url) in enumerate(UNIVERSITY_LIST, 1):
                print(f"[{i}/{total}] Scanning {name}...")
                fetch_admission_data(driver, name, url, csv_writer)
                # Slight delay to prevent rate limiting
                time.sleep(2)

        print(f"\nCompleted! Data saved to '{output_file}'")

    finally:
        driver.quit()

if __name__ == "__main__":
    main()