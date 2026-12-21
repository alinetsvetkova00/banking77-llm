
import sys
import time
import subprocess
import webbrowser

from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
URL = "http://127.0.0.1:5000"

if not (ROOT / "mlflow.db").exists():
    raise SystemExit(
        "База MLflow не найдена. Сначала зарегистрируйте эксперименты."
    )

server = subprocess.Popen(
    [
        sys.executable,
        "-m", "mlflow", "server",
        "--backend-store-uri", "sqlite:///mlflow.db",
        "--host", "127.0.0.1",
        "--port", "5000",
        "--workers", "1"
    ],
    cwd=ROOT
)

try:
    for _ in range(60):

        if server.poll() is not None:
            raise RuntimeError("Не удалось запустить MLflow")

        try:
            with urlopen(URL, timeout=1):
                break
        except OSError:
            time.sleep(1)

    else:
        raise RuntimeError("Сервер не ответил вовремя")

    print("MLflow доступен:", URL)

    webbrowser.open(URL)
    server.wait()

except KeyboardInterrupt:
    print("MLflow остановлен")

finally:
    if server.poll() is None:
        server.terminate()
        server.wait()
