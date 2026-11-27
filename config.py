import os
import json
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

# Discord & App Configuration
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
CONFIG_FILE = Path("config.json")

CHANNEL_START_TUNING = 1561399955493494925
CATEGORY_TUNE_CHANNELS = 1561399892885250098
CHANNEL_CONFIG = 1563929904624443442
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

LOG_DIR = Path("C:/rea_logs")
PIDTOOLBOX_PATH = r"C:\Program Files\PIDToolboxPro\application\PIDtoolboxPro.exe"
ASSETS_DIR = Path("assets")
PROMPTS_DIR = Path("prompts")

LOG_DIR.mkdir(parents=True, exist_ok=True)


def load_ai_config() -> dict:
    """Load cấu hình AI từ file config.json."""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    config = {
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", ""),
        "OPENAI_BASE_URL": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        "OPENAI_MODEL": os.getenv("OPENAI_MODEL", "gpt-4o"),
    }
    save_ai_config(config)
    return config


def save_ai_config(config: dict) -> None:
    """Lưu cấu hình AI vào file config.json."""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)


def get_openai_client() -> OpenAI:
    """Lấy OpenAI client với config mới nhất."""
    config = load_ai_config()
    return OpenAI(
        api_key=config["OPENAI_API_KEY"],
        base_url=config["OPENAI_BASE_URL"],
    )
