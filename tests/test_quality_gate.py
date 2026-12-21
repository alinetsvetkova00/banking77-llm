
import json
import pytest
import pandas as pd

from pathlib import Path
from app.evaluation import calculate_metrics
from pipeline.workflow import validate


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("version, expected", [
    ("baseline", False),
    ("candidate_v2_guarded", True)
])
def test_quality_gate(tmp_path, version, expected):

    results = pd.read_csv(
        ROOT / "artifacts" / f"{version}_results.csv",
        keep_default_na=False
    )

    metrics = calculate_metrics(results)

    (tmp_path / "metrics.json").write_text(
        json.dumps(metrics)
    )

    (tmp_path / "quality_gate.json").write_bytes(
        (ROOT / "data/quality_gate.json").read_bytes()
    )

    if expected:
        validate(tmp_path)
    else:
        with pytest.raises(SystemExit) as error:
            validate(tmp_path)

        assert error.value.code == 1

    validation = json.loads(
        (tmp_path / "validation.json").read_text()
    )

    assert validation["passed"] == expected
