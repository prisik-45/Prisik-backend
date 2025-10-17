import requests
from dotenv import load_dotenv
import os

BASE_URL = "https://api.groq.com/openai/v1"

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

def send_msg(msg, model="openai/gpt-oss-20b", system=None):
    if not GROQ_API_KEY:
        return "Error: GROQ_API_KEY not set"
    header = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": msg})
    data = {
        "model": model,
        "messages": messages
    }
    try:
        response = requests.post(f"{BASE_URL}/chat/completions",
                                 headers=header,
                                 json=data,
                                 timeout=60)
    except requests.RequestException as e:
        return f"Error: {e}"
    if response.status_code != 200:
        return f"Error: {response.status_code} {response.text}"
    try:
        payload = response.json()
        return payload["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError) as e:
        return f"Error parsing model response: {e}. Raw: {response.text}"

def stream_chunks(msg, model="openai/gpt-oss-20b", system=None):
    """Generator yielding content pieces."""
    header = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": msg})
    data = {
        "model": model,
        "messages": messages,
        "stream": True
    }
    try:
        with requests.post(f"{BASE_URL}/chat/completions",
                           headers=header, json=data, stream=True, timeout=60) as r:
            if r.status_code != 200:
                yield f"[Error: HTTP {r.status_code}] {r.text}"
                return
            
            for line in r.iter_lines():
                if not line:
                    continue
                if line.startswith(b"data: "):
                    payload = line[6:]
                    if payload == b"[DONE]":
                        break
                    try:
                        import json
                        j = json.loads(payload)
                        delta = j["choices"][0]["delta"].get("content")
                        if delta:
                            yield delta
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
    except requests.RequestException as e:
        yield f"[Network Error: {str(e)}]"
    except Exception as e:
        yield f"[Error: {str(e)}]"