# Eval Coverage Check Action

Fail a GitHub Actions job when a planned case is missing or lacks a score in a finalized Inspect AI evaluation. One unsuccessful but scored case still satisfies coverage. Keep any score-based policy as a separate step.

**[Try one wrong answer, a crash and a missing case](https://hermes-labs-ai.github.io/eval-coverage-check-action/#counts=%7B%22fail%22%3A1%2C%22error_without_score%22%3A1%2C%22missing_record%22%3A1%7D)** in your browser. Only one of the three cases has a score. Choose **Score all three as wrong** and coverage passes. No account, repository or model required.

Expand **Get a browser link or GitHub workflow** in the result to reproduce the counts in another project. Review the counts before sharing. The link includes them after `#counts=`. Anyone with the link can read them. No case IDs, logs or input hashes are encoded.

## Check your own Inspect run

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
      - uses: hermes-labs-ai/eval-coverage-check-action@718ff60ce8e392c64dfe45cf3258451811e42604 # v0.3.0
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

In a v0.3.0 job summary, choose **Replay these counts in your browser**. Change a count and run the example again. The new workflow will produce its own replay link. If you have a v0.2.0 summary, paste its `counts` JSON into the [browser replay](https://hermes-labs-ai.github.io/eval-coverage-check-action/#replay) under **Edit counts or replay a GitHub report**. The original v0.1.0 prints JSON only.

Open the workflow summary and expand **Reproduce these counts in another repository**. The example works without your logs, a checkout or a model. Copy the workflow into your own repository and run it manually. For example, `{"pass": 1, "missing_record": 1}` fails with one of two cases scored. Change it to `{"pass": 1, "fail": 1}` and run again. Both cases now have scores, so coverage succeeds. Each run produces a fresh example.

The `/replay` action builds synthetic Inspect input in a temporary directory and invokes the same pinned checker. It preserves planned case states, anomaly counts and run status. The example omits original IDs, record order, individual duplicate frequencies, input hashes and native sample totals. Use the root action with a frozen plan and real export for release decisions.

Each valid receipt adds Markdown to the job summary. Its `report` output points to the same Markdown on the runner, ready to include in an evaluation report. Review whether aggregate counts are safe for your audience. Set `summary: 'false'` to skip both the summary and Markdown output. The job still logs the JSON receipt, including counts and input hashes. Its `receipt` output points to the same JSON on the runner when a receipt exists. The action does not upload files. Keep private evaluation data out of public repositories and jobs. Use a trusted workflow and review log or artifact visibility before using real data.

[Eval Coverage Check source, output contract and format details](https://github.com/hermes-labs-ai/eval-coverage-check)

The [standalone page](docs/index.html) includes the MIT-licensed [0.3.0 browser checker](https://github.com/hermes-labs-ai/eval-coverage-check/tree/v0.3.0/browser) from the [static bundle](https://huggingface.co/spaces/hermes-labs-ai/eval-coverage-check/blob/e5a71274710cf8dcb6c9a77a48580bec3a6b32d5/index.html) and an editor for replay counts. Save the HTML file to run it offline. Use public examples on the hosted page. Run `node --test tests/browser.test.mjs` to check the page integrity and synthetic examples.
