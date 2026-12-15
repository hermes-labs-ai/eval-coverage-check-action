"""Build a synthetic Inspect export from a small, closed set of counts."""

import json
import os
import sys
from pathlib import Path

STATES = (
    "pass",
    "fail",
    "scored",
    "explicit_unscored",
    "no_scorer_result",
    "error_with_score",
    "error_with_unscored",
    "error_without_score",
    "missing_record",
    "ambiguous_record",
)
ANOMALIES = ("unknown_records", "duplicate_identities", "duplicate_extra_records")
STATUSES = ("success", "error", "cancelled", "started")


def validate(counts):
    if (
        not isinstance(counts, dict)
        or counts.get("run_status", "success") not in STATUSES
    ):
        raise ValueError("Invalid run status or counts object")
    for key, value in counts.items():
        if key != "run_status" and (
            key not in STATES + ANOMALIES
            or type(value) is not int
            or not 0 <= value <= 10_000
        ):
            raise ValueError("Expected known integer counts in 0..10000")
    planned = sum(counts.get(key, 0) for key in STATES)
    unknown, duplicates, extras = (counts.get(key, 0) for key in ANOMALIES)
    ambiguous = counts.get("ambiguous_record", 0)
    # Each ambiguous planned case needs a duplicate. Any other duplicate
    # identities must be outside the roster and need at least two rows each.
    outside = duplicates - ambiguous
    if outside < 0 or unknown < 2 * outside or extras < duplicates:
        raise ValueError("Inconsistent duplicate counts")
    if not ambiguous and (extras > unknown - outside or (not outside and extras)):
        raise ValueError("No identity can take the extra rows")
    supplied = planned - counts.get("missing_record", 0) + unknown
    # Spend surplus repeats on unknown rows first to stay within the
    # sample limit even if the original run was exactly at that limit.
    unknown_extras = min(extras - ambiguous, unknown - outside) if outside else 0
    supplied += extras - unknown_extras
    if not 1 <= planned <= 10_000 or supplied > 10_000:
        raise ValueError("Expected 1..10000 planned cases and at most 10000 samples")
    return unknown_extras


def fixtures(counts):
    unknown_extras = validate(counts)
    plan, samples = [], []
    values = {
        "pass": "C",
        "fail": "I",
        "scored": 1,
        "error_with_score": 1,
        "explicit_unscored": float("nan"),
        "error_with_unscored": float("nan"),
    }
    for state in STATES:
        for _ in range(counts.get(state, 0)):
            case = {"id": len(plan) + 1, "epoch": 1}
            plan.append(case)
            if state == "missing_record":
                continue
            row = case.copy()
            if state in values:
                row["scores"] = {"grade": {"value": values[state]}}
            if state.startswith("error_"):
                row["error"] = "synthetic"
            samples.append(row)
            if state == "ambiguous_record":
                samples.append(row)

    unknown, duplicates, extras = (counts.get(key, 0) for key in ANOMALIES)
    ambiguous = counts.get("ambiguous_record", 0)
    outside = duplicates - ambiguous
    # The original distribution of repeats is private.
    if ambiguous:
        samples.extend([plan[-1]] * (extras - ambiguous - unknown_extras))
    unique_unknown = unknown - unknown_extras
    for i in range(unique_unknown):
        row = {"id": f"outside-{i}", "epoch": 1}
        samples.append(row)
        if i < outside:
            samples.append(row)
            if i == 0:
                samples.extend([row] * (unknown_extras - outside))
    return plan, {
        "version": 2,
        "status": counts.get("run_status", "success"),
        "eval": {
            "run_id": "synthetic",
            "eval_id": "demo",
            "packages": {"inspect_ai": "0.3.297"},
            "scorers": [{"name": "grade"}],
        },
        "samples": samples,
    }


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    try:
        roster, log = fixtures(json.loads(os.environ["REPLAY_COUNTS"]))
    except (ValueError, RecursionError):
        sys.exit(
            "Invalid replay counts. Check case totals, status and duplicate counts."
        )
    (directory / "plan.json").write_text(json.dumps(roster))
    # Inspect uses bare NaN for an explicitly unscored sample.
    (directory / "run.json").write_text(json.dumps(log))
