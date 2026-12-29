# Eval Coverage Check Action

Fail a GitHub Actions job when a planned case is missing or lacks a score in a finalized Inspect AI evaluation. One unsuccessful but scored case still satisfies coverage. Keep any score-based policy as a separate step.

## Try a report without signing in

One wrong answer, one crash and one missing case. Which of the three has a score? Here is the start of the [full job summary and reusable workflow](https://github.com/hermes-labs-ai/eval-coverage-check/tree/d4660d0cf6bc32f698582086ba0ec8587fe0fea5/examples/classroom#evaluation-coverage--incomplete) for this synthetic run.

### Evaluation coverage · incomplete

**1 of 3 planned cases scored without error**

fail **1** · error without score **1** · missing record **1**

Compare the frozen plan with the export before changing the scorer.

[Replay these counts in your browser](https://hermes-labs-ai.github.io/eval-coverage-check-action/#counts=%7B%22fail%22%3A1%2C%22error_without_score%22%3A1%2C%22missing_record%22%3A1%7D) · The link contains the counts above. Review them before sharing.

Choose **Score all three as wrong** in the browser. Coverage now passes because all three cases have scores. Expand **Get a browser link or GitHub workflow** and try the new link in another tab. No account, repository or model is required.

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
      - uses: hermes-labs-ai/eval-coverage-check-action@c9e87afa4972c92a11d33785256651be4cdbdfcc # v0.3.1
        with:
          log: evals/run.json
          roster: evals/planned.json
          scorer: match
```

The action supports Linux and macOS runners. It installs the hash-pinned [Eval Coverage Check 0.4.2 wheel](https://pypi.org/project/eval-coverage-check/0.4.2/) in a temporary environment. It requires outbound access to GitHub and PyPI for setup. It needs no model, API key or secrets.

| Result | Job behavior |
| --- | --- |
| Every planned case was scored | The action succeeds. |
| A planned case is missing or unscored, or the run is held | The action fails and writes an aggregate receipt. |
| Invalid or unsupported input | The action fails with an error and no receipt. |

**Rescored logs.** From action v0.3.1, a repeated score name can stop the check. Inspect can use `match` for one scoring pass on some cases and another pass on the rest. The action rejects that key and potential numbered variants such as `match1` without a receipt. Keep the original log and use distinct score names or score a separate copy with one scorer.

## Reproduce a coverage gap

In a v0.3.0 or later job summary, choose **Replay these counts in your browser**. Change a count and run the example again. The new workflow will produce its own replay link. If you have a v0.2.0 summary, paste its `counts` JSON into the [browser replay](https://hermes-labs-ai.github.io/eval-coverage-check-action/#replay) under **Edit counts or replay a GitHub report**. The original v0.1.0 prints JSON only.

Open the workflow summary and expand **Reproduce these counts in another repository**. The example works without your logs, a checkout or a model. Copy the workflow into your own repository and run it manually. For example, `{"pass": 1, "missing_record": 1}` fails with one of two cases scored. Change it to `{"pass": 1, "fail": 1}` and run again. Both cases now have scores, so coverage succeeds. Each run produces a fresh example.

The `/replay` action builds synthetic Inspect input in a temporary directory and invokes the same pinned checker. It preserves planned case states, anomaly counts and run status. The example omits original IDs, record order, individual duplicate frequencies, input hashes and native sample totals. Use the root action with a frozen plan and real export for release decisions.

## Give a reviewer the result

A reader without access to the job summary can open the browser link by itself. Check the counts before sharing. Anyone with the link can read them, and the link may remain in browser history. It contains no case IDs, logs or input hashes.

For a public example, use synthetic inputs and keep a reviewed copy of the generated Markdown in your project. The [classroom workflow](https://github.com/hermes-labs-ai/eval-coverage-check/blob/d4660d0cf6bc32f698582086ba0ec8587fe0fea5/.github/workflows/classroom.yml) checks that the report still matches the published text. A second runner receives only the counts and verifies the new link. Neither job writes to the repository.

Each valid receipt adds Markdown to the job summary. Its `report` output points to the same Markdown on the runner, ready to include in an evaluation report. Review whether aggregate counts are safe for your audience. Set `summary: 'false'` to skip both the summary and Markdown output. The job still logs the JSON receipt, including counts and input hashes. Its `receipt` output points to the same JSON on the runner when a receipt exists. The action does not upload files. Keep private evaluation data out of public repositories and jobs. Use a trusted workflow and review log or artifact visibility before using real data.

[Eval Coverage Check source, output contract and format details](https://github.com/hermes-labs-ai/eval-coverage-check)

The [standalone page](https://hermes-labs-ai.github.io/eval-coverage-check-action/) includes the MIT-licensed [0.3.0 browser checker](https://github.com/hermes-labs-ai/eval-coverage-check/tree/v0.3.0/browser) from the [static bundle](https://huggingface.co/spaces/hermes-labs-ai/eval-coverage-check/blob/e5a71274710cf8dcb6c9a77a48580bec3a6b32d5/index.html) with the [0.4.2 scorer guard](https://github.com/hermes-labs-ai/eval-coverage-check/blob/v0.4.2/browser/inspect-json.mjs) and an editor for replay counts. Download the [HTML file](https://github.com/hermes-labs-ai/eval-coverage-check-action/blob/main/docs/index.html) to run it offline. Use public examples on the hosted page. Run `node --test tests/browser.test.mjs` to check the page integrity and synthetic examples.
