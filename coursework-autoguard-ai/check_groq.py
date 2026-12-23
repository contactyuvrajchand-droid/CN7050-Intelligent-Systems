import os
import urllib.request
import urllib.error
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GROQ_API_KEY")

req = urllib.request.Request(
    "https://api.groq.com/openai/v1/models",
    headers={
        "Authorization": f"Bearer {key}",
        "User-Agent": "AutoGuard-AI/1.0",
        "Accept": "application/json"
    }
)

try:
    r = urllib.request.urlopen(req, timeout=20)
    print("HTTP STATUS:", r.status)
    print(r.read().decode()[:1000])
except urllib.error.HTTPError as e:
    print("HTTP STATUS:", e.code)
    print("RESPONSE:", e.read().decode())
except Exception as e:
    print("ERROR:", str(e))
