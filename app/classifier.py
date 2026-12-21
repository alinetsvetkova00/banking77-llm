
import os
import json
import time
import uuid

from urllib.request import Request, urlopen
from app.prompts import PROMPTS, CATEGORIES
from app.security import is_prompt_injection

MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b-instruct")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

OPTIONS = {
    "temperature": 0,
    "seed": 42,
    "num_ctx": 2048,
    "num_predict": 64
}

def classify(text, version="baseline"):

    start = time.perf_counter()
    request_id = str(uuid.uuid4())

    prompt_version = (
        "candidate_v2"
        if version == "candidate_v2_guarded"
        else version
    )

    if version == "candidate_v2_guarded" and is_prompt_injection(text):
        return {
            "request_id": request_id,
            "category": "other",
            "status": "needs_review",
            "version": version,
            "model": MODEL,
            "latency_ms": round(
                (time.perf_counter() - start) * 1000, 2
            ),
            "input_tokens": 0,
            "output_tokens": 0
        }


    # Проверка пустого текста
    if not text.strip():
        category = "other"
        input_tokens = 0
        output_tokens = 0

    else:
        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": PROMPTS[prompt_version]},
                {"role": "user", "content": text}
            ],
            "stream": False,
            "options": OPTIONS,
            "format": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": CATEGORIES
                    }
                },
                "required": ["category"]
            }
        }

        request = Request(
            f"{OLLAMA_URL}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )

        with urlopen(request, timeout=120) as response:
            result = json.load(response)

        category = json.loads(
            result["message"]["content"]
        )["category"]

        if category not in CATEGORIES:
            raise ValueError("Unexpected category")

        input_tokens = result.get("prompt_eval_count", 0)
        output_tokens = result.get("eval_count", 0)

    return {
        "request_id": request_id,
        "category": category,
        "status": "invalid_input" if category == "other" else "success",
        "version": version,
        "model": MODEL,
        "latency_ms": round(
            (time.perf_counter() - start) * 1000, 2
        ),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens
    }
