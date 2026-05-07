import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

# LM Studio Configuration
LM_STUDIO_BASE_URL = os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1")
LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME", "uncategorized") #Meta Llama 3 8B Instruct

# --- SSL ---
# Reads "False" string from .env and converts it to a Python bool
_ssl_verify_str = os.getenv("SSL_VERIFY", "True")
SSL_VERIFY = _ssl_verify_str.strip().lower() != "false"