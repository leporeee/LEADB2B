import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# API Keys
APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN", "")
HUNTER_API_KEY = os.getenv("HUNTER_API_KEY", "")

# Google Sheets (Optional)
GOOGLE_SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")

# Target Data - Sectors
PRIORITY_A = [
    "Dentisti e studi odontoiatrici",
    "Studi legali e avvocati",
    "Medici privati e specialisti",
    "Fisioterapisti e osteopati",
    "Commercialisti e consulenti fiscali",
    "Studi tecnici (architetti, geometri)"
]

PRIORITY_B = [
    "Palestre e centri fitness",
    "Centri estetici e beauty salon",
    "Hotel B&B e strutture ricettive",
    "Agenzie immobiliari",
    "Ristoranti e locali"
]

PRIORITY_C = [
    "Consulenti energetici fotovoltaico",
    "Imprese edili e ristrutturazioni",
    "Autosaloni e concessionarie",
    "Carrozzerie e officine",
    "Wedding planner e event planner",
    "Negozi locali",
    "PMI industriali"
]

# Target Data - Locations
TIER_1 = ["Milano", "Roma"]
TIER_2 = ["Torino", "Bologna", "Firenze", "Napoli"]

MILANO_MUNICIPALITIES = [
    "Sesto San Giovanni", "Cinisello Balsamo",
    "Monza", "Cologno Monzese", "Segrate",
    "Vimodrone", "Cernusco sul Naviglio",
    "Pioltello", "Peschiera Borromeo",
    "San Donato Milanese", "San Giuliano Milanese",
    "Rozzano", "Corsico", "Cesano Boscone",
    "Trezzano sul Naviglio", "Buccinasco"
]

ROMA_MUNICIPALITIES = [
    "Fiumicino", "Ciampino", "Frascati",
    "Marino", "Albano Laziale", "Pomezia",
    "Ardea", "Tivoli", "Guidonia Montecelio",
    "Monterotondo", "Fonte Nuova", "Mentana"
]

# Exclusion Filters
EXCLUDED_BRANDS = [
    "McDonald", "Zara", "Lidl", "Carrefour",
    "Esselunga", "H&M", "Burger King", "KFC",
    "Leroy Merlin", "Ikea", "Eurospin"
]

# Default Test Settings
DEFAULT_TEST = {
    "city": "Milano",
    "sector": "Dentisti e studi odontoiatrici",
    "limit": 3  # Reduced for run_test.py as per requirement
}

# Get the absolute path of the directory where config.py is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Output Paths
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
RAW_DIR = os.path.join(OUTPUT_DIR, "raw")
LOGS_DIR = os.path.join(OUTPUT_DIR, "logs")
BACKUP_DIR = os.path.join(OUTPUT_DIR, "backup")
CHECKPOINT_FILE = os.path.join(OUTPUT_DIR, "checkpoint.json")
FINAL_EXCEL = os.path.join(OUTPUT_DIR, "leads-final.xlsx")

# Ensure directories exist
for d in [OUTPUT_DIR, RAW_DIR, LOGS_DIR, BACKUP_DIR]:
    os.makedirs(d, exist_ok=True)
