
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).parent / ".env"
print(f"Loading env from: {env_path}")
load_dotenv(env_path)

api_key = os.environ.get("GOOGLE_API_KEY")
print(f"GOOGLE_API_KEY present: {bool(api_key)}")
if api_key:
    print(f"GOOGLE_API_KEY length: {len(api_key)}")
    print(f"GOOGLE_API_KEY start: {api_key[:4]}...")

try:
    import google.generativeai as genai
    print("google.generativeai imported successfully")
except ImportError:
    print("google.generativeai FAILED to import")

try:
    import google.genai
    print("google.genai imported successfully")
except ImportError:
    print("google.genai FAILED to import")
