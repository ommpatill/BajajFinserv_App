from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
VECTOR_STORE_DIR = BASE_DIR / "vector_store"

CUSTOMER_DATA_PATH = DATA_DIR / "customer_data.csv"
FACTSHEET_PATH = DATA_DIR / "factsheet.pdf"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

APP_NAME = "Bajaj Finserv AI Assistant"

if not CUSTOMER_DATA_PATH.exists():
    raise FileNotFoundError(f"Customer dataset not found: {CUSTOMER_DATA_PATH}")

if not FACTSHEET_PATH.exists():
    raise FileNotFoundError(f"Factsheet not found: {FACTSHEET_PATH}")
