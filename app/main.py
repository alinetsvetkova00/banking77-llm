
import os
import json
import time
import uuid

from pathlib import Path
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.classifier import classify, MODEL


ROOT = Path(__file__).resolve().parents[1]

RELEASE_PATH = Path(os.getenv(
    "ACTIVE_RELEASE_PATH",
    str(ROOT / "artifacts/active_release.json")
))

LOG_PATH = Path(os.getenv(
    "LOG_PATH",
    str(ROOT / "artifacts/service_requests.jsonl")
))

app = FastAPI(title="Banking77 Classification API")


class PredictRequest(BaseModel):
    text: str = Field(max_length=2000)


def get_release():

    try:
        release = json.loads(
            RELEASE_PATH.read_text(encoding="utf-8")
        )

        if release["quality_gate"] != "PASSED":
            raise ValueError()

        if release["model"] != MODEL:
            raise ValueError()

        return release

    except (OSError, ValueError, KeyError):
        raise HTTPException(
            status_code=503,
            detail="Active release unavailable"
        )


def respond(version, start, input_length, category,
            status, code=200, input_tokens=0,
            output_tokens=0):

    result = {
        "request_id": str(uuid.uuid4()),
        "category": category,
        "status": status,
        "version": version,
        "model": MODEL,
        "latency_ms": round(
            (time.perf_counter() - start) * 1000, 2
        ),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens
    }

    log = {
        **result,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "input_length": input_length,
        "http_status": code
    }

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(log) + "\n")

    print(json.dumps(log), flush=True)

    return JSONResponse(status_code=code, content=result)


@app.get("/health")
def health():

    release = get_release()

    return {
        "status": "ok",
        "version": release["version"]
    }


@app.get("/version")
def version():

    release = get_release()

    return {
        "version": release["version"],
        "model": release["model"],
        "run_id": release["run_id"],
        "quality_gate": release["quality_gate"]
    }


@app.post("/predict")
def predict(request: PredictRequest):

    start = time.perf_counter()
    text = request.text.strip()

    try:
        release = get_release()
        active_version = release["version"]

    except HTTPException:
        return respond(
            "unavailable", start, len(text),
            "other", "release_unavailable", 503
        )

    # Пустой запрос не передается модели
    if not text:
        return respond(
            active_version, start, 0,
            "other", "invalid_input", 422
        )

    try:
        result = classify(text, version=active_version)

    except Exception:
        return respond(
            active_version, start, len(text),
            "other", "model_error", 503
        )

    code = 422 if result["status"] == "invalid_input" else 200

    return respond(
        active_version,
        start,
        len(text),
        result["category"],
        result["status"],
        code,
        result["input_tokens"],
        result["output_tokens"]
    )


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):

    try:
        active_version = get_release()["version"]
    except HTTPException:
        active_version = "unavailable"

    return respond(
        active_version, time.perf_counter(), 0,
        "other", "invalid_input", 422
    )



from fastapi.responses import FileResponse


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(ROOT / "app" / "index.html")
