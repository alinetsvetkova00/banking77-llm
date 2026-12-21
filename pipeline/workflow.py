
import argparse
import hashlib
import json

from pathlib import Path

import pandas as pd

from app.evaluation import evaluate, calculate_metrics
from app.classifier import MODEL, OPTIONS
from app.prompts import PROMPTS

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ARTIFACTS_DIR = ROOT / "artifacts"


def save_json(data, path):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=4),
        encoding="utf-8"
    )


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def prepare(version, run_dir):

    run_dir.mkdir(parents=True, exist_ok=True)

    eval_path = DATA_DIR / "eval_dataset.jsonl"
    gate_path = DATA_DIR / "quality_gate.json"

    config = {
        "version": version,
        "model": MODEL,
        "options": OPTIONS,
        "eval_hash": hashlib.sha256(
            eval_path.read_bytes()
        ).hexdigest(),
        "gate_hash": hashlib.sha256(
            gate_path.read_bytes()
        ).hexdigest()
    }

    config_path = run_dir / "config.json"

    if config_path.exists():
        if load_json(config_path) != config:
            raise RuntimeError(
                "Configuration changed. Use a new run ID."
            )
    else:
        save_json(config, config_path)

        (run_dir / "eval_dataset.jsonl").write_bytes(
            eval_path.read_bytes()
        )

        (run_dir / "quality_gate.json").write_bytes(
            gate_path.read_bytes()
        )

    print("PREPARE: PASSED")


def evaluate_stage(version, run_dir):

    metrics_path = run_dir / "metrics.json"
    results_path = run_dir / "results.csv"

    if metrics_path.exists() and results_path.exists():
        print("EVALUATE: existing results reused")
        return

    dataset = pd.read_json(
        run_dir / "eval_dataset.jsonl",
        lines=True
    )

    results = evaluate(dataset, version)
    metrics = calculate_metrics(results)

    results.to_csv(results_path, index=False)

    save_json(metrics, metrics_path)

    print("EVALUATE: PASSED")


def validate(run_dir):

    metrics = load_json(run_dir / "metrics.json")
    quality_gate = load_json(run_dir / "quality_gate.json")

    checks = {
        name: metrics[name] >= threshold
        for name, threshold in quality_gate.items()
    }

    passed = all(checks.values())

    validation = {
        "passed": passed,
        "checks": checks,
        "metrics": metrics
    }

    save_json(validation, run_dir / "validation.json")

    print("VALIDATE:", "PASSED" if passed else "FAILED")

    if not passed:
        raise SystemExit(1)


def publish(run_dir):

    validation = load_json(run_dir / "validation.json")

    if not validation["passed"]:
        raise RuntimeError("Release blocked by Quality Gate")

    config = load_json(run_dir / "config.json")

    release = {
        "run_id": run_dir.name,
        "version": config["version"],
        "model": config["model"],
        "quality_gate": "PASSED",
        "metrics": validation["metrics"]
    }

    releases_dir = ARTIFACTS_DIR / "releases"
    releases_dir.mkdir(parents=True, exist_ok=True)

    save_json(
        release,
        releases_dir / f"{run_dir.name}.json"
    )

    save_json(
        release,
        ARTIFACTS_DIR / "active_release.json"
    )

    print("PUBLISH: PASSED")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "stage",
        choices=[
            "prepare",
            "evaluate",
            "validate",
            "publish",
            "all"
        ]
    )

    parser.add_argument("--version", required=True)
    parser.add_argument("--run-id", required=True)

    args = parser.parse_args()

    allowed_versions = set(PROMPTS) | {"candidate_v2_guarded"}

    if args.version not in allowed_versions:
        parser.error("Unknown classifier version")

    run_dir = ARTIFACTS_DIR / "pipeline" / args.run_id

    if args.stage in ["prepare", "all"]:
        prepare(args.version, run_dir)

    if args.stage in ["evaluate", "all"]:
        evaluate_stage(args.version, run_dir)

    if args.stage in ["validate", "all"]:
        validate(run_dir)

    if args.stage in ["publish", "all"]:
        publish(run_dir)
