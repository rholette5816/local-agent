import requests
import config


def generate(prompt, model=None, num_ctx=None, temperature=None):
    payload = {
        "model": model or config.MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_ctx": num_ctx or config.NUM_CTX,
            "temperature": config.TEMPERATURE if temperature is None else temperature,
        },
    }
    r = requests.post(
        f"{config.OLLAMA_URL}/api/generate",
        json=payload,
        timeout=config.TIMEOUT_SECONDS,
    )
    r.raise_for_status()
    return r.json()["response"]
