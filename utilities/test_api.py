
from pathlib import Path
import os

from dotenv import load_dotenv
from openai import OpenAI

# Locate the project root and load its .env file.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError("OPENAI_API_KEY is missing from .env")

client = OpenAI(
    api_key=api_key,
    base_url=os.getenv(
        "BASE_URL",
        "https://api.customer.one/api/v1/euri"
    )
)

response = client.chat.completions.create(
    model=os.getenv("LLM_MODEL", "gpt-4.1-nano"),
    messages=[
        {"role": "user", "content": "Hello"}
    ]
)

print(response.choices[0].message.content)
