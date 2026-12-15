"""Render a GitHub job summary using only checked counts and fixed vocabulary."""

import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote

# The runner uses isolated Python. Import only from this action's scripts.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import ANOMALIES, STATES, validate

REPO = "hermes-labs-ai/eval-coverage-check-action"


def action_ref(env):
    ref = env.get("COVERAGE_REF", "")
    if env.get("COVERAGE_REPO", "").lower() == REPO and re.fullmatch(
        r"[a-f0-9]{40}|v[0-9]+\.[0-9]+\.[0-9]+", ref
    ):
        return ref
    if (
        env.get("GITHUB_REPOSITORY") == REPO
        and env.get("GITHUB_EVENT_NAME") == "push"
        and re.fullmatch(r"[a-f0-9]{40}", env.get("GITHUB_SHA", ""))
    ):
        return env["GITHUB_SHA"]
    return "main"


def render(receipt, env):
    counts = {key: receipt["states"][key] for key in STATES}
    counts.update({key: receipt["anomalies"][key] for key in ANOMALIES})
    counts["run_status"] = receipt["run_status"]
    validate(counts)
    verdict = receipt["status"]
    if verdict not in ("complete", "incomplete", "held"):
        raise ValueError("Invalid coverage status")
    planned = sum(counts[k] for k in STATES)
    scored = sum(counts[k] for k in ("pass", "fail", "scored"))
    if counts["run_status"] == "success":
        del counts["run_status"]
    compact = {k: v for k, v in counts.items() if v}
    pattern = json.dumps(compact)
    fragment = quote(json.dumps(compact, separators=(",", ":")), safe="")
    breakdown = " · ".join(f"{k.replace('_', ' ')} **{v}**" for k, v in compact.items())
    if verdict == "held":
        advice = "Check run status, unexpected IDs and repeated attempts before interpreting scores."
    elif counts["missing_record"]:
        advice = "Compare the frozen plan with the export before changing the scorer."
    elif verdict == "incomplete":
        advice = "Check scorer output and sample errors for the cases without a usable score."
    else:
        advice = "A failing answer still counts as scored. Apply any quality threshold separately."
    label = (
        "Synthetic replay"
        if env.get("COVERAGE_SYNTHETIC") == "true"
        else "Evaluation coverage"
    )
    ref = action_ref(env)
    expected = "succeed" if verdict == "complete" else "fail the coverage check"
    return f"""### {label} · {verdict}

**{scored} of {planned} planned cases scored without error**

{breakdown}

{advice}

[Replay these counts in your browser](https://hermes-labs-ai.github.io/eval-coverage-check-action/#counts={fragment}) · The link contains the counts above. Review them before sharing.

<details>
<summary>Reproduce these counts in another repository</summary>

Save as `.github/workflows/coverage-demo.yml` on the default branch and choose **Run workflow**.
Expect it to **{expected}**. The example creates synthetic records from these counts.
It cannot recover the original cases or explain their cause.

```yaml
name: Replay evaluation coverage
on: workflow_dispatch
permissions: {{}}
jobs:
  replay:
    runs-on: ubuntu-latest
    steps:
      - uses: {REPO}/replay@{ref}
        with:
          counts: '{pattern}'
```

Compare `{{"pass": {planned}}}` with `{{"pass": {planned - 1}, "missing_record": 1}}` to see one missing case change the result.

For real data, grant `contents: read`, add a checkout step and replace the replay step with this one.
Use your own paths and scorer key.

```yaml
- uses: {REPO}@{ref}
  with:
    log: evals/run.json
    roster: evals/planned.json
    scorer: match
```

</details>

[Check your own Inspect export with Eval Coverage Check](https://github.com/{REPO}/tree/{ref}#eval-coverage-check-action) · [Try the local browser checker](https://hermes-labs.ai/research/examples/eval-coverage-check/index.html#your-run)
"""


if __name__ == "__main__":
    print(render(json.loads(Path(sys.argv[1]).read_text()), os.environ))
