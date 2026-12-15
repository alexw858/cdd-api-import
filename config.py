# load configuration and hardcoded constants such as mapping template
import os
from dotenv import load_dotenv
import logging
# from credential_utils import get_api_key

load_dotenv()

#Logging Configuration
LOG_FILE = "cdd_import.log"

logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s', 
    handlers=[
        logging.FileHandler(LOG_FILE), 
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


SHARED_FOLDER = os.environ.get("SHARED_FOLDER")

VAULT_ID = os.getenv("CDD_VAULT_ID")


MAPPING_TEMPLATE = os.environ.get("MAPPING_TEMPLATE")

#grab all possible analytical file fields in SDF for each chemical
ANALYTICAL_FILE_FIELDS = [
    name.strip()
    for name in os.environ.get("ANALYTICAL_FILE_FIELDS", "").split(",")
    if name.strip()
]

#SMTP Credentials
# # SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
# SMTP_HOST = os.environ.get("SMTP_HOST")
# SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
# SMTP_USER = os.environ.get("SMTP_USER") #TESTING
# SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD") #TESTING
# # SMTP_FROM = os.environ.get("SMTP_FROM")

#Internal SMTP relay (preferred; no authentication needed)
RELAY_HOST = os.environ.get("RELAY_HOST")
RELAY_PORT = int(os.environ.get("RELAY_PORT", 25))
RELAY_FROM = os.environ.get("RELAY_FROM")

#Fallback SMTP account for sending emails if internal relay host not working (any provider; requires login)
FALLBACK_SMTP_HOST = os.environ.get("FALLBACK_SMTP_HOST")
FALLBACK_SMTP_PORT = int(os.environ.get("FALLBACK_SMTP_PORT", 587))
FALLBACK_SMTP_USER = os.environ.get("FALLBACK_SMTP_USER")
FALLBACK_SMTP_PASSWORD = os.environ.get("FALLBACK_SMTP_PASSWORD")
FALLBACK_SMTP_FROM = os.environ.get("FALLBACK_SMTP_FROM") or FALLBACK_SMTP_USER #override for some providers using login name that isn't an email address