# Eval Coverage Check Action

Fail a GitHub Actions job when a planned case is missing or lacks a score in a finalized Inspect AI evaluation. One unsuccessful but scored case still satisfies coverage. Keep any score-based policy as a separate step.

Use a frozen plan prepared independently of the evaluation export. The roster is a JSON array of case IDs and epochs, such as `[{"id":"case-a","epoch":1}]`. The input log is the full Inspect AI JSON export, not a native `.eval` archive. The scorer name has to match the key in the export.

```yaml
name: Check evaluation coverage
on: [push, workflow_dispatch]
permissions:
  contents: read
jobs:
  coverage:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          persist-credentials: false
      - uses: hermes-labs-ai/eval-coverage-check-action@main
        with:
          log: evals/run.json
          roster: evals/planned.json
          scorer: match
```

The action supports Linux and macOS runners. It installs the hash-pinned [Eval Coverage Check 0.3.0 wheel](https://pypi.org/project/eval-coverage-check/0.3.0/) in a temporary environment. It requires outbound access to GitHub and PyPI for setup. It needs no model, API key or secrets.

| Result | Job behavior |
| --- | --- |
| Every planned case was scored | The action succeeds. |
| A planned case is missing or unscored, or the run is held | The action fails and writes an aggregate receipt. |
| Invalid or unsupported input | The action fails with an error and no receipt. |

## Reproduce a coverage gap

The example tracks `main` for the summary feature. Pin both actions to a reviewed full commit SHA for repeatable runs. The original `v0.1.0` prints JSON only.

Open the workflow summary and expand **Reproduce these counts in another repository**. The example works without your logs, a checkout or a model. Copy the workflow into your own repository and run it manually. For example, `{"pass": 1, "missing_record": 1}` fails with one of two cases scored. Change it to `{"pass": 1, "fail": 1}` and run again. Both cases now have scores, so coverage succeeds. Each run produces a fresh example.

The `/replay` action builds synthetic Inspect input in a temporary directory and invokes the same pinned checker. It preserves planned case states, anomaly counts and run status. The example omits original IDs, record order, individual duplicate frequencies, input hashes and native sample totals. Use the root action with a frozen plan and real export for release decisions.

Each valid receipt adds Markdown to the job summary. Its `report` output points to the same Markdown on the runner, ready to include in an evaluation report. Review whether aggregate counts are safe for your audience. Set `summary: 'false'` to skip both the summary and Markdown output. The job still logs the JSON receipt, including counts and input hashes. Its `receipt` output points to the same JSON on the runner when a receipt exists. The action does not upload files. Keep private evaluation data out of public repositories and jobs. Use a trusted workflow and review log or artifact visibility before using real data.

[Eval Coverage Check source, output contract and format details](https://github.com/hermes-labs-ai/eval-coverage-check)
