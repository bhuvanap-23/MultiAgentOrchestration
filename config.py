import os

from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("MODEL", "gpt-4.1-mini")


def price(name):
    value = os.getenv(name)
    return float(value) if value else None


def require_keys():
    for key in ("OPENAI_API_KEY", "TAVILY_API_KEY"):
        if not os.getenv(key):
            raise SystemExit(f"Live mode requires {key}. See .env.example")
