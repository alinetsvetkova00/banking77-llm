FROM python:3.10-slim

WORKDIR /service

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV OLLAMA_URL=http://host.docker.internal:11434
ENV OLLAMA_MODEL=qwen2.5:3b-instruct

COPY requirements-api.txt .

RUN pip install --no-cache-dir -r requirements-api.txt

RUN useradd --create-home appuser \
    && mkdir -p artifacts \
    && chown appuser:appuser artifacts

COPY --chown=appuser:appuser app/ app/
COPY --chown=appuser:appuser artifacts/active_release.json artifacts/active_release.json

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
