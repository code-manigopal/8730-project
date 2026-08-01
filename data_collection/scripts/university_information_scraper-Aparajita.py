import csv
import time
import concurrent.futures
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------
MAX_WORKERS = 5     

# Options: 'admissions' (Original Flow) OR 'ratios' (New Flow)
SCRAPE_MODE = 'admissions' 

# Output filename changes based on mode to prevent overwriting
OUTPUT_FILE = 'university_ratios.csv' if SCRAPE_MODE == 'ratios' else 'university_admissions.csv'

UNIVERSITY_LIST = [
    ("Anna University", "https://www.topuniversities.com/universities/anna-university"),
    ("Banking Academy of Vietnam", "https://www.topuniversities.com/universities/banking-academy-vietnam"),
    ("BRAC University", "https://www.topuniversities.com/universities/brac-university"),
    ("Brock University", "https://www.topuniversities.com/universities/brock-university"),
    ("COMSATS University", "https://www.topuniversities.com/universities/comsats-university-islamabad"),
    ("Covenant University", "https://www.topuniversities.com/universities/covenant-university-nigeria"),
    ("Dongbei University of Finance and Economics", "https://www.topuniversities.com/universities/dongbei-university-finance-economics"),
    ("East China Normal University", "https://www.topuniversities.com/universities/east-china-normal-university"),
    ("East West University", "https://www.topuniversities.com/universities/east-west-university"),
    ("Foreign Trade University", "https://www.topuniversities.com/universities/foreign-trade-university"),
    ("Forman Christian College", "https://www.topuniversities.com/universities/forman-christian-college"),
    ("Guru Gobind Singh Indraprastha University", "https://www.topuniversities.com/universities/guru-gobind-singh-indraprastha-university"),
    ("Independent University", "https://www.topuniversities.com/universities/independent-university-bangladesh"),
    ("Institute of Business Administration", "https://www.topuniversities.com/universities/institute-business-administration-iba"),
    ("Institute of Business Management", "https://www.topuniversities.com/universities/institute-business-management-karachi"),
    ("Islamic Azad University", "https://www.topuniversities.com/universities/islamic-azad-university"),
    ("Jahangirnagar University", "https://www.topuniversities.com/universities/jahangirnagar-university"),
    ("Jawaharlal Nehru Technological University", "https://www.topuniversities.com/universities/jawaharlal-nehru-technological-university-anantapur-ananthapuramu"),
    ("Jimei University", "https://www.topuniversities.com/universities/jimei-university"),
    ("Kwame Nkrumah University of Science & Technology", "https://www.topuniversities.com/universities/kwame-nkrumah-university-science-technology"),
    ("Lahore School of Economics", "https://www.topuniversities.com/universities/lahore-school-economics"),
    ("McMaster University", "https://www.topuniversities.com/universities/mcmaster-university"),
    ("National University of Science and Technology", "https://www.topuniversities.com/universities/national-university-sciences-technology-nust-islamabad"),
    ("North South University", "https://www.topuniversities.com/universities/north-south-university"),
    ("Queen's University", "https://www.topuniversities.com/universities/queens-university-kingston"),
    ("Shanghai University of International Business and Economics", "https://www.topuniversities.com/universities/shanghai-university-international-business-economics"),
    ("Tribhuvan University", "https://www.topuniversities.com/universities/tribhuvan-university"),
    ("Universidad Cooperativa de Colombia", "https://www.topuniversities.com/universities/universidad-cooperativa-de-colombia"),
    ("University of Benin", "https://www.topuniversities.com/universities/university-benin-nigeria"),
    ("University of Dhaka", "https://www.topuniversities.com/universities/university-dhaka"),
    ("University of Economics Ho Chi Minh City", "https://www.topuniversities.com/universities/university-economics-ho-chi-minh-city-viet-nam"),
    ("University of Ghana", "https://www.topuniversities.com/universities/university-ghana"),
    ("University of Guelph", "https://www.topuniversities.com/universities/university-guelph"),
    ("University of Lagos", "https://www.topuniversities.com/universities/university-lagos"),
    ("University of Mumbai", "https://www.topuniversities.com/universities/university-mumbai"),
    ("University of Ottawa", "https://www.topuniversities.com/universities/university-ottawa"),
    ("University of the Punjab", "https://www.topuniversities.com/universities/university-punjab"),
    ("University of Toronto", "https://www.topuniversities.com/universities/university-toronto"),
    ("University of Waterloo", "https://www.topuniversities.com/universities/university-waterloo"),
    ("University of Windsor", "https://www.topuniversities.com/universities/university-windsor"),
    ("Vellore Institute of Technology", "https://www.topuniversities.com/universities/vellore-institute-technology-vit-vellore-india"),
    ("Vietnam National University - Ho Chi Minh City", "https://www.topuniversities.com/universities/viet-nam-national-university-ho-chi-minh-city-vnu-hcm"),
    ("Visveswaraiah Technological University", "https://www.topuniversities.com/universities/visveswaraiah-technological-university"),
    ("Western University", "https://www.topuniversities.com/universities/western-university"),
    ("York University", "https://www.topuniversities.com/universities/york-university")
]


# Paste your full list here
SOURCE_UNIVERSITY_LIST = [
    ("Aachen University", "https://www.topuniversities.com/universities/rwth-aachen-university"),
    ("Auckland University of Technology (AUT)", "https://www.topuniversities.com/universities/auckland-university-technology-aut"),
    ("Australian National University", "https://www.topuniversities.com/universities/australian-national-university-anu"),
    ("Autonomous University of Nuevo León", "https://www.topuniversities.com/universities/universidad-autonoma-de-nuevo-leon"),
    ("Beijing Institute of Technology", "https://www.topuniversities.com/universities/beijing-institute-technology"),
    ("Binghamton University", "https://www.topuniversities.com/universities/binghamton-university-suny"),
    ("Brno University of Technology", "https://www.topuniversities.com/universities/brno-university-technology"),
    ("Central Queensland University", "https://www.topuniversities.com/universities/central-queensland-university-cquniversity-australia"),
    ("Charles Darwin University", "https://www.topuniversities.com/universities/charles-darwin-university"),
    ("Charles III University of Madrid", "https://www.topuniversities.com/universities/universidad-carlos-iii-de-madrid-uc3m"),
    ("Charles Sturt University", "https://www.topuniversities.com/universities/charles-sturt-university"),
    ("Chonnam National University", "https://www.topuniversities.com/universities/chonnam-national-university"),
    ("Chulalongkorn University", "https://www.topuniversities.com/universities/chulalongkorn-university"),
    ("Chungnam National University", "https://www.topuniversities.com/universities/chungnam-national-university"),
    ("City University of New York (CUNY)", "https://www.topuniversities.com/universities/city-university-new-york"),
    ("College of William & Mary", "https://www.topuniversities.com/universities/william-mary"),
    ("Concordia University", "https://www.topuniversities.com/universities/concordia-university"),
    ("Curtin University of Technology", "https://www.topuniversities.com/universities/curtin-university"),
    ("Dalhousie University", "https://www.topuniversities.com/universities/dalhousie-university"),
    ("Dalian University of Technology", "https://www.topuniversities.com/universities/dalian-university-technology"),
    ("Deakin University", "https://www.topuniversities.com/universities/deakin-university"),
    ("East China University of Science and Technology", "https://www.topuniversities.com/universities/east-china-university-science-technology"),
    ("Edith Cowan University", "https://www.topuniversities.com/universities/edith-cowan-university"),
    ("Erasmus University", "https://www.topuniversities.com/universities/erasmus-university-rotterdam"),
    ("Flinders University", "https://www.topuniversities.com/universities/flinders-university"),
    ("Florida International University", "https://www.topuniversities.com/universities/florida-international-university"),
    ("Friedrich Schiller University Jena", "https://www.topuniversities.com/universities/universitat-jena"),
    ("Fudan University", "https://www.topuniversities.com/universities/fudan-university"),
    ("George Mason University", "https://www.topuniversities.com/universities/george-mason-university"),
    ("Georgia Institute of Technology", "https://www.topuniversities.com/universities/georgia-institute-technology"),
    ("Georgia State University", "https://www.topuniversities.com/universities/georgia-state-university"),
    ("Griffith University", "https://www.topuniversities.com/universities/griffith-university"),
    ("Harbin Institute of Technology", "https://www.topuniversities.com/universities/harbin-institute-technology"),
    ("Hitotsubashi University", "https://www.topuniversities.com/universities/hitotsubashi-university"),
    ("Hohai University", "https://www.topuniversities.com/universities/hohai-university"),
    ("Huazhong University of Science & Technology", "https://www.topuniversities.com/universities/huazhong-university-science-technology"),
    ("Inha University", "https://www.topuniversities.com/universities/inha-university"),
    ("James Cook University", "https://www.topuniversities.com/universities/james-cook-university"),
    ("Jinan University", "https://www.topuniversities.com/universities/jinan-university"),
    ("Kazan Federal University", "https://www.topuniversities.com/universities/kazan-volga-region-federal-university"),
    ("King's College London (KCL)", "https://www.topuniversities.com/universities/kings-college-london"),
    ("Kobe University", "https://www.topuniversities.com/universities/kobe-university"),
    ("Konkuk University", "https://www.topuniversities.com/universities/konkuk-university"),
    ("Korea Advanced Institute of Science and Technology (KAIST)", "https://www.topuniversities.com/universities/kaist-korea-advanced-institute-science-technology"),
    ("Korea University", "https://www.topuniversities.com/universities/korea-university"),
    ("Kyoto University", "https://www.topuniversities.com/universities/kyoto-university"),
    ("Kyung Hee University", "https://www.topuniversities.com/universities/kyung-hee-university"),
    ("Kyushu University", "https://www.topuniversities.com/universities/kyushu-university"),
    ("La Trobe University", "https://www.topuniversities.com/universities/la-trobe-university"),
    ("Laval Uniersity", "https://www.topuniversities.com/universities/universite-laval"),
    ("Lomonosov Moscow State University", "https://www.topuniversities.com/universities/lomonosov-moscow-state-university"),
    ("Maastricht University", "https://www.topuniversities.com/universities/maastricht-university"),
    ("Massey University", "https://www.topuniversities.com/universities/massey-university"),
    ("McGill University", "https://www.topuniversities.com/universities/mcgill-university"),
    ("McMaster University", "https://www.topuniversities.com/universities/mcmaster-university"),
    ("Michigan State University", "https://www.topuniversities.com/universities/michigan-state-university"),
    ("Monash University", "https://www.topuniversities.com/universities/monash-university"),
    ("Murdoch University", "https://www.topuniversities.com/universities/murdoch-university"),
    ("Nanjing University", "https://www.topuniversities.com/universities/nanjing-university"),
    ("Nankai University", "https://www.topuniversities.com/universities/nankai-university"),
    ("Nanyang Technological University (NTU)", "https://www.topuniversities.com/universities/nanyang-technological-university-singapore-ntu"),
    ("National University of Singapore", "https://www.topuniversities.com/universities/national-university-singapore-nus"),
    ("North Carolina State University", "https://www.topuniversities.com/universities/north-carolina-state-university"),
    ("North-West University", "https://www.topuniversities.com/universities/north-west-university"),
    ("Northern Illinois University", "https://www.topuniversities.com/universities/northern-illinois-university"),
    ("Paris Dauphine University (PSL)", "https://www.topuniversities.com/universities/universite-psl"),
    ("Peking University", "https://www.topuniversities.com/universities/peking-university"),
    ("Penn State", "https://www.topuniversities.com/universities/pennsylvania-state-university"),
    ("Plekhanov Russian University of Economics", "https://www.topuniversities.com/universities/plekhanov-russian-university-economics"),
    ("Queen's University", "https://www.topuniversities.com/universities/queens-university-kingston"),
    ("Queensland University of Technology (QUT)", "https://www.topuniversities.com/universities/queensland-university-technology-qut"),
    ("RMIT University", "https://www.topuniversities.com/universities/rmit-university"),
    ("Rhodes University", "https://www.topuniversities.com/universities/rhodes-university"),
    ("Saint Petersburg State University", "https://www.topuniversities.com/universities/saint-petersburg-state-university"),
    ("Saxion University of Applied Sciences", "https://www.topuniversities.com/universities/saxion-university-applied-sciences"),
    ("Sejong University", "https://www.topuniversities.com/universities/sejong-university"),
    ("Seoul National University (SNU)", "https://www.topuniversities.com/universities/seoul-national-university"),
    ("Shandong University", "https://www.topuniversities.com/universities/shandong-university"),
    ("Shanghai International Studies University", "https://www.topuniversities.com/universities/shanghai-international-studies-university"),
    ("Shanghai University", "https://www.topuniversities.com/universities/shanghai-university"),
    ("Shanghai University of Finance and Economics", "https://www.topuniversities.com/universities/shanghai-university-finance-economics"),
    ("Simon Fraser University", "https://www.topuniversities.com/universities/simon-fraser-university"),
    ("Singapore Management University", "https://www.topuniversities.com/universities/singapore-management-university"),
    ("Sogang University", "https://www.topuniversities.com/universities/sogang-university"),
    ("Southern Cross University", "https://www.topuniversities.com/universities/southern-cross-university"),
    ("Southwest University of Finance and Economics", "https://www.topuniversities.com/universities/southwestern-university-finance-economics"),
    ("Stellenbosch University", "https://www.topuniversities.com/universities/stellenbosch-university"),
    ("Stony Brook University", "https://www.topuniversities.com/universities/stony-brook-university-state-university-new-york"),
    ("Sun Yat-Sen University", "https://www.topuniversities.com/universities/sun-yat-sen-university"),
    ("Sungkyunkwan University (SKK)", "https://www.topuniversities.com/universities/sungkyunkwan-university-skku"),
    ("Swinburne University of Technology", "https://www.topuniversities.com/universities/swinburne-university-technology"),
    ("Swiss Federal Institute of Technology in Lausanne (EPFL)", "https://www.topuniversities.com/universities/ecole-polytechnique-federale-de-lausanne-epfl"),
    ("TU Berlin", "https://www.topuniversities.com/universities/technische-universitat-berlin-tu-berlin"),
    ("Technical University of Madrid", "https://www.topuniversities.com/universities/universidad-politecnica-de-madrid"),
    ("Temple University", "https://www.topuniversities.com/universities/temple-university"),
    ("Texas A&M University", "https://www.topuniversities.com/universities/texas-am-university"),
    ("Texas Tech University", "https://www.topuniversities.com/universities/texas-tech-university"),
    ("The London School of Economics and Political Science (LSE)", "https://www.topuniversities.com/universities/london-school-economics-political-science-lse"),
    ("The University of Adelaide", "https://www.topuniversities.com/universities/university-adelaide"),
    ("The University of Auckland", "https://www.topuniversities.com/universities/university-auckland"),
    ("The University of Manchester", "https://www.topuniversities.com/universities/university-manchester"),
    ("The University of New England", "https://www.topuniversities.com/universities/university-new-england"),
    ("The University of North Carolina at Chapel Hill", "https://www.topuniversities.com/universities/university-north-carolina-chapel-hill"),
    ("The University of Queensland", "https://www.topuniversities.com/universities/university-queensland"),
    ("The University of Texas at Arlington", "https://www.topuniversities.com/universities/university-texas-arlington"),
    ("The University of Texas at Dallas", "https://www.topuniversities.com/universities/university-texas-dallas"),
    ("The University of Western Australia", "https://www.topuniversities.com/universities/university-western-australia"),
    ("Tongji University", "https://www.topuniversities.com/universities/tongji-university"),
    ("Tsinghua University", "https://www.topuniversities.com/universities/tsinghua-university"),
    ("UNC Charlotte", "https://www.topuniversities.com/universities/university-north-carolina-charlotte"),
    ("United Arab Emirates University", "https://www.topuniversities.com/universities/united-arab-emirates-university"),
    ("Universitat Oberta de Catalunya (UOC)", "https://www.topuniversities.com/universities/universitat-oberta-de-catalunya-uoc"),
    ("Universitty of Potsdam", "https://www.topuniversities.com/universities/universitat-potsdam"),
    ("University College London (UCL)", "https://www.topuniversities.com/universities/ucl"),
    ("University at Albany (SUNY)", "https://www.topuniversities.com/universities/university-albany-suny"),
    ("University at Buffalo", "https://www.topuniversities.com/universities/university-buffalo-suny"),
    ("University of Alberta", "https://www.topuniversities.com/universities/university-alberta"),
    ("University of Amsterdam", "https://www.topuniversities.com/universities/university-amsterdam"),
    ("University of Barcelona", "https://www.topuniversities.com/universities/university-barcelona"),
    ("University of British Columbia (UBC)", "https://www.topuniversities.com/universities/university-british-columbia"),
    ("University of Calgary", "https://www.topuniversities.com/universities/university-calgary"),
    ("University of California, Berkeley", "https://www.topuniversities.com/universities/university-california-berkeley-ucb"),
    ("University of California, Davis", "https://www.topuniversities.com/universities/university-california-davis"),
    ("University of California, Los Angeles", "https://www.topuniversities.com/universities/university-california-los-angeles-ucla"),
    ("University of California, San Diego", "https://www.topuniversities.com/universities/university-california-san-diego-ucsd"),
    ("University of Cambridge", "https://www.topuniversities.com/universities/university-cambridge"),
    ("University of Canberra", "https://www.topuniversities.com/universities/university-canberra"),
    ("University of Canterbury", "https://www.topuniversities.com/universities/university-canterbury"),
    ("University of Cape Town", "https://www.topuniversities.com/universities/university-cape-town"),
    ("University of Central Florida", "https://www.topuniversities.com/universities/university-central-florida"),
    ("University of Edinburgh", "https://www.topuniversities.com/universities/university-edinburgh"),
    ("University of Electronic Science & Technology of China", "https://www.topuniversities.com/universities/university-electronic-science-technology-china"),
    ("University of Florida", "https://www.topuniversities.com/universities/university-florida"),
    ("University of Freiburg", "https://www.topuniversities.com/universities/albert-ludwigs-universitaet-freiburg"),
    ("University of Geneva", "https://www.topuniversities.com/universities/university-geneva"),
    ("University of Georgia", "https://www.topuniversities.com/universities/university-georgia"),
    ("University of Glasgow", "https://www.topuniversities.com/universities/university-glasgow"),
    ("University of Hamburg", "https://www.topuniversities.com/universities/universitat-hamburg"),
    ("University of Houston", "https://www.topuniversities.com/universities/university-houston"),
    ("University of Illinois at Chicago", "https://www.topuniversities.com/universities/university-illinois-chicago-uic"),
    ("University of Illinois at Urbana-Champaign", "https://www.topuniversities.com/universities/university-illinois-urbana-champaign"),
    ("University of Italian Switzerland (USI), Lugano", "https://www.topuniversities.com/universities/usi-universita-della-svizzera-italiana"),
    ("University of KwaZulu-Natal", "https://www.topuniversities.com/universities/university-kwazulu-natal"),
    ("University of Lausanne", "https://www.topuniversities.com/universities/university-lausanne"),
    ("University of Leeds", "https://www.topuniversities.com/universities/university-leeds"),
    ("University of Manitoba", "https://www.topuniversities.com/universities/university-manitoba"),
    ("University of Massachusetts Amherst", "https://www.topuniversities.com/universities/university-massachusetts-amherst"),
    ("University of Massachusetts Boston", "https://www.topuniversities.com/universities/university-massachusetts-boston"),
    ("University of Michigan", "https://www.topuniversities.com/universities/university-michigan-ann-arbor"),
    ("University of New Brunswick", "https://www.topuniversities.com/universities/university-new-brunswick"),
    ("University of New South Wales (UNSW)", "https://www.topuniversities.com/universities/university-new-south-wales-unsw-sydney"),
    ("University of Newcastle", "https://www.topuniversities.com/universities/university-newcastle-australia-uon"),
    ("University of North Texas", "https://www.topuniversities.com/universities/university-north-texas"),
    ("University of Otago", "https://www.topuniversities.com/universities/university-otago"),
    ("University of Ottawa", "https://www.topuniversities.com/universities/university-ottawa"),
    ("University of Oxford", "https://www.topuniversities.com/universities/university-oxford"),
    ("University of Pisa", "https://www.topuniversities.com/universities/university-pisa"),
    ("University of Pittsburgh", "https://www.topuniversities.com/universities/university-pittsburgh"),
    ("University of Pretoria", "https://www.topuniversities.com/universities/university-pretoria"),
    ("University of Saskatchewan", "https://www.topuniversities.com/universities/university-saskatchewan"),
    ("University of Science and Technology Beijing", "https://www.topuniversities.com/universities/university-science-technology-beijing"),
    ("University of Science and Technology of China", "https://www.topuniversities.com/universities/university-science-technology-china"),
    ("University of South Africa", "https://www.topuniversities.com/universities/university-south-africa"),
    ("University of South Florida", "https://www.topuniversities.com/universities/university-south-florida"),
    ("University of Southampton", "https://www.topuniversities.com/universities/university-southampton"),
    ("University of Southern Queensland", "https://www.topuniversities.com/universities/university-southern-queensland"),
    ("University of St. Gallen", "https://www.topuniversities.com/universities/university-st-gallen-hsg"),
    ("University of Strathclyde", "https://www.topuniversities.com/universities/university-strathclyde"),
    ("University of Sydney", "https://www.topuniversities.com/universities/university-sydney"),
    ("University of Tasmania", "https://www.topuniversities.com/universities/university-tasmania"),
    ("University of Technology, Sydney (UTS)", "https://www.topuniversities.com/universities/university-technology-sydney"),
    ("University of Texas at Austin", "https://www.topuniversities.com/universities/university-texas-austin"),
    ("University of Toronto", "https://www.topuniversities.com/universities/university-toronto"),
    ("University of Turin", "https://www.topuniversities.com/universities/university-turin"),
    ("University of Valencia", "https://www.topuniversities.com/universities/universitat-de-valencia"),
    ("University of Victoria", "https://www.topuniversities.com/universities/university-victoria-uvic"),
    ("University of Virginia", "https://www.topuniversities.com/universities/university-virginia"),
    ("University of Waikato", "https://www.topuniversities.com/universities/university-waikato"),
    ("University of Warsaw", "https://www.topuniversities.com/universities/university-warsaw"),
    ("University of Warwick", "https://www.topuniversities.com/universities/university-warwick"),
    ("University of Western Sydney", "https://www.topuniversities.com/universities/western-sydney-university"),
    ("University of Windsor", "https://www.topuniversities.com/universities/university-windsor"),
    ("University of Witwatersrand", "https://www.topuniversities.com/universities/university-witwatersrand"),
    ("University of Zurich", "https://www.topuniversities.com/universities/university-zurich"),
    ("Victoria University", "https://www.topuniversities.com/universities/victoria-university"),
    ("Victoria University of Wellington", "https://www.topuniversities.com/universities/victoria-university-wellington"),
    ("Virginia Commonwealth University", "https://www.topuniversities.com/universities/virginia-commonwealth-university"),
    ("Virginia Tech", "https://www.topuniversities.com/universities/virginia-polytechnic-institute-state-university"),
    ("Warsaw School of Economics", "https://www.topuniversities.com/universities/sgh-warsaw-school-economics"),
    ("Western University", "https://www.topuniversities.com/universities/western-university"),
    ("Wuhan University", "https://www.topuniversities.com/universities/wuhan-university"),
    ("Xi'an Jiaotong University", "https://www.topuniversities.com/universities/xian-jiaotong-university"),
    ("Xiamen University", "https://www.topuniversities.com/universities/xiamen-university"),
    ("Yonsei University", "https://www.topuniversities.com/universities/yonsei-university"),
    ("York University", "https://www.topuniversities.com/universities/york-university"),
    ("Zhejiang University", "https://www.topuniversities.com/universities/zhejiang-university"),
    ("Zurich University of Applied Sciences", "https://www.topuniversities.com/universities/zurich-university-applied-sciences-zhaw")
]


# --------------------------------------------------
# DRIVER SETUP
# --------------------------------------------------
def create_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    prefs = {"profile.managed_default_content_settings.images": 2} # Block images
    options.add_experimental_option("prefs", prefs)
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

# --------------------------------------------------
# NEW HELPER METHOD: RATIOS SCRAPER
# --------------------------------------------------
def scrape_ratios_logic(driver, uni_name):
    """
    Scrapes Students & Staff stats and QS Criteria Ratios.
    Returns a single tuple row matching the requested CSV structure.
    """
    wait = WebDriverWait(driver, 10)
    
    # Initialize Data Dictionary with Default Values
    data = {
        "TotalStudents": "N/A", "TotalUGStudents%": "N/A", "Total PGStudents%": "N/A",
        "InternationalStudents": "N/A", "UGInternationalStudents%": "N/A", "PGInternationalStudents%": "N/A",
        "TotalFacultyStaff": "N/A", "DomesticStaff%": "N/A", "InternationalStaff%": "N/A",
        "AcademicReputation": "N/A", "CitationsPerFaculty": "N/A", "EmploymentOutcomes": "N/A",
        "EmployerReputation": "N/A", "FacultyStudentRatio": "N/A", "InternationalFacultyRatio": "N/A",
        "InternationalResearchNetwork": "N/A", "InternationalStudentDiversity": "N/A", 
        "InternationalStudentRatio": "N/A", "Sustainability": "N/A"
    }

    # ---------------------------
    # 1. Scrape Students & Staff
    # ---------------------------
    try:
        # Click accordion if it exists
        try:
            btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Students & Staff')]")))
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
            driver.execute_script("arguments[0].click();", btn)
            time.sleep(1) # Short sleep for animation
        except:
            pass # It might already be open or missing

        # Find all subsections (Total Students, Int Students, Faculty)
        subsections = driver.find_elements(By.XPATH, "//div[contains(@class, 'studstaff-subsection')]")
        
        for sub in subsections:
            try:
                title = sub.find_element(By.XPATH, ".//label[contains(@class, 'studstaff-subsection-title')]").text.strip().lower()
                count = sub.find_element(By.XPATH, ".//div[contains(@class, 'studstaff-subsection-count')]").text.strip()
                
                # Helper to get percentage based on label text inside this subsection
                def get_sub_stat(label_text):
                    try:
                        return sub.find_element(By.XPATH, f".//label[contains(text(), \"{label_text}\")]/following-sibling::div[contains(@class, 'total-count')]").text.strip()
                    except:
                        return "N/A"

                if "total students" in title:
                    data["TotalStudents"] = count
                    data["TotalUGStudents%"] = get_sub_stat("UG students")
                    data["Total PGStudents%"] = get_sub_stat("PG students")
                
                elif "international students" in title:
                    data["InternationalStudents"] = count
                    data["UGInternationalStudents%"] = get_sub_stat("UG students")
                    data["PGInternationalStudents%"] = get_sub_stat("PG students")
                
                elif "total faculty" in title:
                    data["TotalFacultyStaff"] = count
                    data["DomesticStaff%"] = get_sub_stat("Domestic staff")
                    data["InternationalStaff%"] = get_sub_stat("Int'l staff") # Note: Check exact text "Int'l" or "International" in HTML
                    if data["InternationalStaff%"] == "N/A":
                         data["InternationalStaff%"] = get_sub_stat("International staff") # Fallback
            except:
                continue
    except Exception as e:
        pass # Section might not exist

    # ---------------------------
    # 2. Scrape QS Criteria Ratios (Progress Bars)
    # ---------------------------
    try:
        progress_containers = driver.find_elements(By.XPATH, "//div[contains(@class, 'progress-container')]")
        for container in progress_containers:
            try:
                p_title = container.find_element(By.XPATH, ".//div[contains(@class, 'progress-title')]").text.strip()
                p_score = container.find_element(By.XPATH, ".//div[contains(@class, 'progress-score')]").text.strip()
                
                # Map Title to Dictionary Key
                key_map = {
                    "Academic Reputation": "AcademicReputation",
                    "Citations per Faculty": "CitationsPerFaculty",
                    "Employment Outcomes": "EmploymentOutcomes",
                    "Employer Reputation": "EmployerReputation",
                    "Faculty Student Ratio": "FacultyStudentRatio",
                    "International Faculty Ratio": "InternationalFacultyRatio",
                    "International Research Network": "InternationalResearchNetwork",
                    "International Student Diversity": "InternationalStudentDiversity",
                    "International Student Ratio": "InternationalStudentRatio",
                    "Sustainability": "Sustainability"
                }
                
                if p_title in key_map:
                    data[key_map[p_title]] = p_score
            except:
                continue
    except:
        pass

    # Return Tuple in exact CSV Order
    return [(
        uni_name, 
        data["TotalStudents"], data["TotalUGStudents%"], data["Total PGStudents%"],
        data["InternationalStudents"], data["UGInternationalStudents%"], data["PGInternationalStudents%"],
        data["TotalFacultyStaff"], data["DomesticStaff%"], data["InternationalStaff%"],
        data["AcademicReputation"], data["CitationsPerFaculty"], data["EmploymentOutcomes"],
        data["EmployerReputation"], data["FacultyStudentRatio"], data["InternationalFacultyRatio"],
        data["InternationalResearchNetwork"], data["InternationalStudentDiversity"],
        data["InternationalStudentRatio"], data["Sustainability"]
    )]

# --------------------------------------------------
# WORKER FUNCTION
# --------------------------------------------------
def scrape_single_university(uni_data, scrape_mode='admissions'):
    """
    Main worker function.
    scrape_mode: 'admissions' (Original) or 'ratios' (New Request)
    """
    uni_name, url = uni_data
    driver = create_driver()
    
    final_rows = []

    try:
        if "topuniversities.com" not in url:
            # Handle non-target URLs gracefully
            placeholder = "N/A"
            if scrape_mode == 'ratios':
                # Return empty row with correct length for ratios
                final_rows = [(uni_name,) + (placeholder,)*19]
            else:
                final_rows = [(uni_name, "N/A", "External Site", "", "", "", "", "", "")]
            return final_rows

        driver.get(url)
        
        # -----------------------------------------
        # MODE SWITCHING LOGIC
        # -----------------------------------------
        if scrape_mode == 'ratios':
            # --- NEW FLOW ---
            final_rows = scrape_ratios_logic(driver, uni_name)
        else:
            # --- EXISTING FLOW (Admissions) ---
            wait = WebDriverWait(driver, 10)
            
            # 1. QS Rank
            qs_rank = "N/A"
            try:
                rank_element = driver.find_element(By.XPATH, "//div[contains(@class, 'single-badge')]//div[contains(@class, 'badge-description')]//h3")
                qs_rank = rank_element.text.replace("QS World University Rankings", "").replace("#", "").replace("=", "").strip()
            except:
                pass

            # 2. Open Tab
            try:
                admissions_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//h2[contains(text(), 'Admissions')]/parent::button | //button[contains(., 'Admissions')]")))
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", admissions_btn)
                driver.execute_script("arguments[0].click();", admissions_btn)
                wait.until(EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'admission_inner')]")))
            except:
                pass 

            # 3. Scrape Sections
            found_data = {} 
            try:
                container = driver.find_element(By.XPATH, "//div[contains(@class, 'admission_inner')]")
                sections = container.find_elements(By.XPATH, ".//div[contains(@class, 'univ-section')]")

                for section in sections:
                    try:
                        degree_type = section.find_element(By.XPATH, ".//h4[contains(@class, 'univ-section-title')]").text.strip()
                    except:
                        continue

                    scores = {"GPA": "", "GMAT": "", "IELTS": "", "TOEFL": "", "PTE": "", "DUOLINGO": ""}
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
                    
                    if degree_type in found_data:
                        existing = found_data[degree_type]
                        for key in scores:
                            if not existing[key] and scores[key]:
                                existing[key] = scores[key]
                    else:
                        found_data[degree_type] = scores

            except Exception:
                 pass

            if not found_data:
                 final_rows.append((uni_name, qs_rank, "Data Not Found", "", "", "", "", "", ""))
            else:
                for degree, s in found_data.items():
                    final_rows.append((
                        uni_name, qs_rank, degree, 
                        s["GPA"], s["GMAT"], s["IELTS"], 
                        s["TOEFL"], s["PTE"], s["DUOLINGO"]
                    ))
    
    except Exception as e:
        print(f"Error scraping {uni_name}: {e}")
    
    finally:
        driver.quit()
        print(f"Finished: {uni_name} ({len(final_rows)} rows) - Mode: {scrape_mode}")
        return final_rows

# --------------------------------------------------
# MAIN EXECUTION
# --------------------------------------------------
def main():
    # Deduplicate Input URL List
    unique_map = {url: name for name, url in UNIVERSITY_LIST}
    clean_list = [(name, url) for url, name in unique_map.items()]
    
    print(f"Starting Scrape for {len(clean_list)} universities. MODE: {SCRAPE_MODE.upper()}")
    start_time = time.time()
    
    all_rows = []
    
    # We pass the SCRAPE_MODE to the worker function
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Create a partial call or lambda to pass the extra argument
        future_to_uni = {executor.submit(scrape_single_university, uni, SCRAPE_MODE): uni for uni in clean_list}
        
        for future in concurrent.futures.as_completed(future_to_uni):
            try:
                data = future.result()
                all_rows.extend(data)
            except Exception as exc:
                print(f'Exception: {exc}')

    # Define Headers based on Mode
    if SCRAPE_MODE == 'ratios':
        headers = [
            'UniversityName', 'TotalStudents', 'TotalUGStudents%', 'Total PGStudents%', 
            'InternationalStudents', 'UGInternationalStudents%', 'PGInternationalStudents%', 
            'TotalFacultyStaff', 'DomesticStaff%', 'InternationalStaff%', 
            'AcademicReputation', 'CitationsPerFaculty', 'EmploymentOutcomes', 
            'EmployerReputation', 'FacultyStudentRatio', 'InternationalFacultyRatio', 
            'InternationalResearchNetwork', 'InternationalStudentDiversity', 
            'InternationalStudentRatio', 'Sustainability'
        ]
    else:
        headers = ['UniversityName', 'QSWorldRank', 'DegreeType', 'GPA', 'GMAT', 'IELTS', 'TOEFL', 'PTE', 'DUOLINGO']

    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as csvfile:
        csv_writer = csv.writer(csvfile)
        csv_writer.writerow(headers)
        csv_writer.writerows(all_rows)

    duration = time.time() - start_time
    print(f"\nCompleted in {duration:.2f} seconds.")
    print(f"Data saved to '{OUTPUT_FILE}'")

if __name__ == "__main__":
    main()