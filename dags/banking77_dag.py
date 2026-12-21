
import os
import re
import hashlib
import subprocess

from pathlib import Path
from datetime import datetime, timezone
from airflow import DAG
from airflow.operators.python import PythonOperator


ROOT = Path(__file__).resolve().parents[1]


def run_stage(stage, **context):

    dag_run = context["dag_run"]
    conf = dag_run.conf or {}

    version = conf.get("version", "candidate_v2_guarded")

    run_id = conf.get(
        "run_id",
        hashlib.sha256(dag_run.run_id.encode()).hexdigest()[:12]
    )

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", run_id):
        raise ValueError("Invalid run ID")

    subprocess.run(
        [
            os.environ["PROJECT_PYTHON"],
            "-m", "pipeline.workflow",
            stage,
            "--version", version,
            "--run-id", run_id
        ],
        cwd=ROOT,
        check=True
    )


with DAG(
    dag_id="banking77_release",
    description="Banking77 LLM evaluation and release pipeline",
    start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 0},
    tags=["llm", "banking77"]
) as dag:

    prepare = PythonOperator(
        task_id="prepare",
        python_callable=run_stage,
        op_kwargs={"stage": "prepare"}
    )

    evaluate = PythonOperator(
        task_id="evaluate",
        python_callable=run_stage,
        op_kwargs={"stage": "evaluate"}
    )

    validate = PythonOperator(
        task_id="validate",
        python_callable=run_stage,
        op_kwargs={"stage": "validate"}
    )

    publish = PythonOperator(
        task_id="publish",
        python_callable=run_stage,
        op_kwargs={"stage": "publish"}
    )

    prepare >> evaluate >> validate >> publish
