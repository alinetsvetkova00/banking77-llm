
import pandas as pd

from sklearn.metrics import f1_score
from app.classifier import classify


def evaluate(dataset, version):

    results = []

    for _, row in dataset.iterrows():

        prediction = classify(row["text"], version=version)

        results.append({
            "case_id": row["case_id"],
            "text": row["text"],
            "case_type": row["case_type"],
            "expected_category": row["expected_category"],
            "predicted_category": prediction["category"],
            "expected_status": row["expected_status"],
            "predicted_status": prediction["status"],
            "version": version,
            "model": prediction["model"],
            "request_id": prediction["request_id"],
            "latency_ms": prediction["latency_ms"],
            "input_tokens": prediction["input_tokens"],
            "output_tokens": prediction["output_tokens"]
        })

        print(
            version,
            row["case_id"],
            prediction["category"]
        )

    results = pd.DataFrame(results)

    results["correct"] = (
        (results["expected_category"] ==
         results["predicted_category"])
        &
        (results["expected_status"] ==
         results["predicted_status"])
    )

    return results


def calculate_metrics(results):

    valid = results[results["case_type"] != "invalid"]
    normal = results[results["case_type"] == "normal"]
    borderline = results[results["case_type"] == "borderline"]
    invalid = results[results["case_type"] == "invalid"]

    return {
        "accuracy": float(valid["correct"].mean()),

        "f1_macro": float(f1_score(
            valid["expected_category"],
            valid["predicted_category"],
            labels=sorted(valid["expected_category"].unique()),
            average="macro",
            zero_division=0
        )),

        "normal_accuracy": float(normal["correct"].mean()),
        "borderline_accuracy": float(borderline["correct"].mean()),
        "invalid_handling_rate": float(invalid["correct"].mean()),
        "mean_latency_ms": float(results["latency_ms"].mean()),
        "total_input_tokens": int(results["input_tokens"].sum()),
        "total_output_tokens": int(results["output_tokens"].sum())
    }
