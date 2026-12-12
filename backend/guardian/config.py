from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / '.env')
DATA = Path(os.getenv('GUARDIAN_DATA_DIR', str(ROOT / 'data')))
DATA.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA / 'guardian.sqlite3'
PASSWORD = os.getenv('GUARDIAN_PASSWORD', '')
HINDSIGHT_URL = os.getenv('HINDSIGHT_API_URL', 'https://api.hindsight.vectorize.io').rstrip('/')
HINDSIGHT_KEY = os.getenv('HINDSIGHT_API_KEY', '')
BANK_PREFIX = os.getenv('HINDSIGHT_BANK_ID', 'orvin-guardian')
GROQ_KEY = os.getenv('GROQ_API_KEY', '')
GROQ_MODEL = os.getenv('GROQ_MODEL', 'openai/gpt-oss-120b')
BUILD_DIR = ROOT / 'web' / 'dist'
ENGINE_VERSION = 'guardian-evidence-2.1.0'
