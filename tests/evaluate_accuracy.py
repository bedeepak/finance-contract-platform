"""
Accuracy evaluation script for the clause extraction engine.
Computes Precision, Recall, and F1 Score against the synthetic contracts dataset.

Usage:
    python tests/evaluate_accuracy.py

Requires:
    - datasets/synthetic_contracts.json
    - Backend service code accessible via PYTHONPATH
"""
import sys
import os
import json
from typing import Dict, List, Tuple
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.rule_engine import extract_clauses

DATASETS_DIR = os.path.join(os.path.dirname(__file__), "..", "datasets")
CLAUSE_TYPES = ["indemnity", "sla", "termination", "liability", "confidentiality", "renewal", "payment_terms"]
RISK_LEVELS = ["low", "medium", "high"]


def load_dataset() -> List[dict]:
    path = os.path.join(DATASETS_DIR, "synthetic_contracts.json")
    with open(path) as f:
        return json.load(f)


def evaluate_detection(dataset: List[dict]) -> Dict:
    """
    Evaluate clause TYPE detection: does the engine detect the correct clause types?
    """
    tp = defaultdict(int)  # true positives
    fp = defaultdict(int)  # false positives
    fn = defaultdict(int)  # false negatives

    for sample in dataset:
        text = sample["text"]
        labels = sample["labels"]

        detected = extract_clauses(text)
        detected_types = {c.clause_type for c in detected}

        for clause_type in CLAUSE_TYPES:
            label = labels.get(clause_type, {})
            is_present = label.get("present", False)

            if is_present and clause_type in detected_types:
                tp[clause_type] += 1
            elif not is_present and clause_type in detected_types:
                fp[clause_type] += 1
            elif is_present and clause_type not in detected_types:
                fn[clause_type] += 1

    return {"tp": dict(tp), "fp": dict(fp), "fn": dict(fn)}


def evaluate_risk_scoring(dataset: List[dict]) -> Dict:
    """
    Evaluate risk level accuracy: does the engine correctly score risk?
    Only evaluates clauses that are present (present=True) in labels.
    """
    correct = defaultdict(int)
    total = defaultdict(int)
    confusion = defaultdict(lambda: defaultdict(int))  # actual -> predicted

    for sample in dataset:
        text = sample["text"]
        labels = sample["labels"]

        detected = extract_clauses(text)
        detected_by_type = {c.clause_type: c for c in detected}

        for clause_type in CLAUSE_TYPES:
            label = labels.get(clause_type, {})
            if not label.get("present", False):
                continue

            expected_risk = label.get("risk")
            if expected_risk is None:
                continue

            total[clause_type] += 1
            if clause_type in detected_by_type:
                predicted_risk = detected_by_type[clause_type].risk_level
                confusion[expected_risk][predicted_risk] += 1
                if predicted_risk == expected_risk:
                    correct[clause_type] += 1

    return {"correct": dict(correct), "total": dict(total), "confusion": {k: dict(v) for k, v in confusion.items()}}


def compute_metrics(tp: dict, fp: dict, fn: dict) -> Dict:
    """Compute precision, recall, F1 per clause type and overall."""
    results = {}
    total_tp = total_fp = total_fn = 0

    for clause_type in CLAUSE_TYPES:
        t = tp.get(clause_type, 0)
        f_p = fp.get(clause_type, 0)
        f_n = fn.get(clause_type, 0)

        precision = t / (t + f_p) if (t + f_p) > 0 else 0.0
        recall = t / (t + f_n) if (t + f_n) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

        results[clause_type] = {
            "tp": t, "fp": f_p, "fn": f_n,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        }
        total_tp += t
        total_fp += f_p
        total_fn += f_n

    # Macro average
    macro_precision = sum(r["precision"] for r in results.values()) / len(CLAUSE_TYPES)
    macro_recall = sum(r["recall"] for r in results.values()) / len(CLAUSE_TYPES)
    macro_f1 = sum(r["f1"] for r in results.values()) / len(CLAUSE_TYPES)

    # Micro average
    micro_precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
    micro_recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
    micro_f1 = 2 * micro_precision * micro_recall / (micro_precision + micro_recall) if (micro_precision + micro_recall) > 0 else 0.0

    results["_macro_avg"] = {
        "precision": round(macro_precision, 4),
        "recall": round(macro_recall, 4),
        "f1": round(macro_f1, 4),
    }
    results["_micro_avg"] = {
        "precision": round(micro_precision, 4),
        "recall": round(micro_recall, 4),
        "f1": round(micro_f1, 4),
    }
    return results


def print_report(detection_results: dict, risk_results: dict):
    """Print a formatted evaluation report."""
    print("\n" + "=" * 70)
    print("  CLAUSE EXTRACTION ENGINE - ACCURACY EVALUATION REPORT")
    print("=" * 70)

    tp = detection_results["tp"]
    fp = detection_results["fp"]
    fn = detection_results["fn"]
    metrics = compute_metrics(tp, fp, fn)

    print("\n📊 CLAUSE DETECTION METRICS (Presence Detection)")
    print("-" * 70)
    print(f"{'Clause Type':<20} {'TP':>4} {'FP':>4} {'FN':>4} {'Precision':>10} {'Recall':>8} {'F1':>8}")
    print("-" * 70)

    for ct in CLAUSE_TYPES:
        m = metrics[ct]
        print(f"{ct:<20} {m['tp']:>4} {m['fp']:>4} {m['fn']:>4} "
              f"{m['precision']:>10.2%} {m['recall']:>8.2%} {m['f1']:>8.2%}")

    print("-" * 70)
    mm = metrics["_macro_avg"]
    mi = metrics["_micro_avg"]
    print(f"{'MACRO AVERAGE':<20} {'':>4} {'':>4} {'':>4} "
          f"{mm['precision']:>10.2%} {mm['recall']:>8.2%} {mm['f1']:>8.2%}")
    print(f"{'MICRO AVERAGE':<20} {'':>4} {'':>4} {'':>4} "
          f"{mi['precision']:>10.2%} {mi['recall']:>8.2%} {mi['f1']:>8.2%}")

    print("\n📊 RISK SCORING ACCURACY (per clause type)")
    print("-" * 50)
    correct = risk_results["correct"]
    total = risk_results["total"]

    overall_correct = 0
    overall_total = 0
    for ct in CLAUSE_TYPES:
        c = correct.get(ct, 0)
        t = total.get(ct, 0)
        acc = c / t if t > 0 else 0.0
        print(f"  {ct:<20}: {c:>2}/{t:<2} = {acc:.1%}")
        overall_correct += c
        overall_total += t

    overall_acc = overall_correct / overall_total if overall_total > 0 else 0.0
    print(f"\n  {'OVERALL RISK ACCURACY':<20}: {overall_correct}/{overall_total} = {overall_acc:.1%}")

    print("\n📊 RISK CONFUSION MATRIX")
    print("-" * 50)
    print(f"{'Actual\\Predicted':<12}", end="")
    for rl in RISK_LEVELS:
        print(f"  {rl:>8}", end="")
    print()
    confusion = risk_results["confusion"]
    for actual in RISK_LEVELS:
        print(f"  {actual:<12}", end="")
        for predicted in RISK_LEVELS:
            count = confusion.get(actual, {}).get(predicted, 0)
            print(f"  {count:>8}", end="")
        print()

    print("\n" + "=" * 70)
    print("  SUMMARY")
    print("=" * 70)
    print(f"  Detection F1 (Macro):  {mm['f1']:.2%}")
    print(f"  Detection F1 (Micro):  {mi['f1']:.2%}")
    print(f"  Risk Accuracy:         {overall_acc:.2%}")
    print()

    # Interpretation
    if mi["f1"] >= 0.80:
        print("  ✅ EXCELLENT detection performance (F1 >= 80%)")
    elif mi["f1"] >= 0.65:
        print("  ✅ GOOD detection performance (F1 >= 65%)")
    elif mi["f1"] >= 0.50:
        print("  ⚠️  MODERATE detection performance (F1 >= 50%)")
    else:
        print("  ❌ POOR detection performance (F1 < 50%)")

    if overall_acc >= 0.70:
        print("  ✅ GOOD risk scoring accuracy (>= 70%)")
    elif overall_acc >= 0.50:
        print("  ⚠️  MODERATE risk scoring accuracy (>= 50%)")
    else:
        print("  ❌ POOR risk scoring accuracy (< 50%)")

    print("=" * 70 + "\n")


def save_results(detection_results: dict, risk_results: dict):
    """Save evaluation results to JSON."""
    tp = detection_results["tp"]
    fp = detection_results["fp"]
    fn = detection_results["fn"]
    metrics = compute_metrics(tp, fp, fn)

    output = {
        "detection_metrics": metrics,
        "risk_accuracy": {
            "per_type": {
                ct: {
                    "correct": risk_results["correct"].get(ct, 0),
                    "total": risk_results["total"].get(ct, 0),
                    "accuracy": round(
                        risk_results["correct"].get(ct, 0) /
                        risk_results["total"].get(ct, 1), 4
                    ),
                }
                for ct in CLAUSE_TYPES
            },
            "confusion_matrix": risk_results["confusion"],
        },
    }

    out_path = os.path.join(os.path.dirname(__file__), "evaluation_results.json")
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\n  Results saved to: {out_path}")


if __name__ == "__main__":
    print("\nLoading synthetic contracts dataset...")
    dataset = load_dataset()
    print(f"Loaded {len(dataset)} contracts.")

    print("Running clause detection evaluation...")
    detection_results = evaluate_detection(dataset)

    print("Running risk scoring evaluation...")
    risk_results = evaluate_risk_scoring(dataset)

    print_report(detection_results, risk_results)
    save_results(detection_results, risk_results)
