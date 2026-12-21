
import argparse
import json
import re
import os

from pathlib import Path
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"


def rollback(run_id):

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", run_id):
        raise ValueError("Invalid release ID")

    target = ARTIFACTS / "releases" / f"{run_id}.json"

    release = json.loads(
        target.read_text(encoding="utf-8")
    )

    gate = json.loads(
        (ROOT / "data/quality_gate.json").read_text()
    )

    if release["quality_gate"] != "PASSED" or not all(
        release["metrics"][name] >= threshold
        for name, threshold in gate.items()
    ):
        raise RuntimeError("Rollback blocked by Quality Gate")

    active_path = ARTIFACTS / "active_release.json"

    previous = json.loads(
        active_path.read_text(encoding="utf-8")
    )

    temp_path = active_path.with_suffix(".tmp")

    temp_path.write_text(
        json.dumps(release, indent=4),
        encoding="utf-8"
    )

    os.replace(temp_path, active_path)

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "from_release": previous["run_id"],
        "to_release": release["run_id"],
        "status": "success"
    }

    with (ARTIFACTS / "rollback_log.jsonl").open("a") as f:
        f.write(json.dumps(event) + "\n")

    print("ROLLBACK: PASSED")
    print("Active release:", release["run_id"])


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)

    args = parser.parse_args()

    rollback(args.run_id)
