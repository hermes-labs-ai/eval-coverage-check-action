#!/usr/bin/env bash
set -euo pipefail

environment="$(mktemp -d "${RUNNER_TEMP}/eval-coverage-check.XXXXXX")"
trap 'rm -rf "$environment"' EXIT
"$PYTHON_PATH" -I -m venv "$environment"

cat > "$environment/requirements.txt" <<'LOCK'
eval-coverage-check==0.3.0 --hash=sha256:b86d1bf5c726541ecd7d28116876d31829bf974f867df153868acadce6cff289
LOCK
"$environment/bin/python" -I -m pip --isolated install --disable-pip-version-check \
  --index-url https://pypi.org/simple --no-deps --only-binary=:all: --require-hashes \
  --requirement "$environment/requirements.txt"

receipt="$(mktemp "${RUNNER_TEMP}/eval-coverage-receipt.XXXXXX")"
status=0
"$environment/bin/python" -I -m eval_coverage_check inspect -- \
  "$INSPECT_LOG" "$PLANNED_ROSTER" "$SCORER_KEY" > "$receipt" || status=$?
if [[ -s "$receipt" ]]; then
  printf 'receipt=%s\n' "$receipt" >> "$GITHUB_OUTPUT"
  cat "$receipt"
  if [[ "${COVERAGE_SUMMARY:-true}" == true && -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    if report="$(mktemp "${RUNNER_TEMP}/eval-coverage-report.XXXXXX")" &&
        "$environment/bin/python" -I -B "$(dirname "$0")/summary.py" "$receipt" > "$report" &&
        cat "$report" >> "$GITHUB_STEP_SUMMARY"; then
      printf 'report=%s\n' "$report" >> "$GITHUB_OUTPUT" || echo "::warning::Report path unavailable."
    else
      echo "::warning::Could not write the coverage summary."
    fi
  fi
else
  rm -f "$receipt"
fi
exit "$status"
