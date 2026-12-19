import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';

const html = readFileSync(new URL('../docs/index.html', import.meta.url), 'utf8');
const readme = readFileSync(new URL('../README.md', import.meta.url), 'utf8');
const code = html.split('<script type="module">')[1].split('</script>')[0];

test('bundled page pins both inline assets and disables network requests', () => {
  const style = html.split('<style>')[1].split('</style>')[0];
  for (const [kind, body] of [['script', code], ['style', style]]) {
    const hash = createHash('sha256').update(body).digest('base64');
    assert.ok(html.includes(`${kind}-src 'sha256-${hash}'`));
  }
  assert.match(html, /connect-src 'none'/);
});

// Use the exact standalone functions, without DOM bindings or network access.
const core = code.slice(0, code.indexOf('var $ ='));
const generator = code.slice(code.indexOf('const anomalyKeys'), code.indexOf('function showReplay'));
const {compact, synthetic, parseInput, audit, EXAMPLE, normalizeInspect} = vm.runInNewContext(
  core + generator + '\n({compact, synthetic, parseInput, audit, EXAMPLE, normalizeInspect})', {TextEncoder});

test('Marketplace link yields the classroom result and a reusable example', () => {
  const fragment = readme.match(/#counts=([^)]+)/)[1];
  const counts = parseInput(decodeURIComponent(fragment));
  const {summary} = synthetic(counts);
  assert.equal(summary.score_without_error_cases, 1);
  assert.equal(summary.planned_cases, 3);
  assert.equal(summary.status, 'incomplete');
  assert.equal(JSON.stringify(compact(summary)), JSON.stringify(counts));
  assert.equal(synthetic({fail: 3}).summary.status, 'complete');
});

test('preserve holds, omit raw data and reject invalid shapes', () => {
  for (const counts of [
    {pass: 1, run_status: 'cancelled'},
    {pass: 1, unknown_records: 5, duplicate_identities: 1, duplicate_extra_records: 3},
    {ambiguous_record: 1, unknown_records: 3, duplicate_identities: 2, duplicate_extra_records: 5},
  ]) {
    const {summary} = synthetic(counts);
    assert.equal(summary.status, 'held');
    assert.equal(JSON.stringify(compact({...summary, id: 'private'})), JSON.stringify(counts));
  }
  for (const invalid of [{}, {pass: 1, id: 1}, {pass: 10001}, {pass: -1},
      {fail: true}, {ambiguous_record: 1}, {pass: 1, run_status: 'arbitrary'}]) {
    assert.throws(() => synthetic(invalid));
  }
  assert.throws(() => parseInput('{"fail":1,"fail":2}'));
});

test('the five-case example has no native run status to pass to the replay action', () => {
  const original = audit(EXAMPLE).summary;
  const pattern = compact(original);
  assert.equal(original.run_status, 'not_supplied');
  assert.ok(!Object.hasOwn(pattern, 'run_status'));
  assert.deepEqual(synthetic(pattern).summary.states, original.states);
});

test('the setup and exported workflows both pin a release with browser links', () => {
  const pin = 'c9e87afa4972c92a11d33785256651be4cdbdfcc'; // v0.3.1
  const root = 'hermes-labs-ai/eval-coverage-check-action';
  assert.ok(readme.includes(`uses: ${root}@${pin} # v0.3.1`));
  assert.ok(code.includes(`uses: ${root}/replay@${pin}\n`));
});

test('a key shared by two scoring passes cannot produce a complete receipt', () => {
  const plan = [{id: 1, epoch: 1}, {id: 2, epoch: 1}];
  const log = {
    version: 2, status: 'success',
    eval: {run_id: 'example', eval_id: 'retry', packages: {inspect_ai: '0.3.297'},
           scorers: [{name: 'grade'}, {name: 'grade'}]},
    samples: [
      {...plan[0], scores: {grade: {value: 'C'}}},
      {...plan[1], scores: {grade: {value: 'I'}, grade1: {value: 'C'}}},
    ],
  };
  for (const key of ['grade', 'grade1']) {
    assert.throws(() => normalizeInspect(log, plan, key), /Repeated Inspect scorer name/);
  }
  log.eval.scorers[1].score_name = 'other';
  assert.equal(audit(normalizeInspect(log, plan, 'grade').input).summary.status, 'complete');
});

test('offline instructions use the same release as the runner', () => {
  const runner = readFileSync(new URL('../scripts/run-action.sh', import.meta.url), 'utf8');
  const version = runner.match(/eval-coverage-check==([0-9.]+) --hash=/)[1];
  const url = 'https://github.com/hermes-labs-ai/eval-coverage-check';
  assert.ok(html.includes(url + '/releases/download/v' + version + '/eval-coverage-check.zip'));
  assert.ok(html.includes(url + '/blob/v' + version + '/browser/README.md'));
});

test('the free analysis precedes a fixed, private route to paid help', () => {
  const aside = html.match(/<aside role="note">([\s\S]*?)<\/aside>/)[1];
  const guide = 'https://hermes-labs.ai/research/inspect-ai-score-missing-samples';
  const brief = 'https://hermes-labs.ai/?lead_origin=eval-coverage#written-brief';
  const links = Array.from(aside.matchAll(/<a [^>]*href="([^"]+)"/g), m => m[1]);
  assert.deepEqual(links, [guide, brief]);
  assert.ok(aside.includes('rel="noopener noreferrer" href="' + brief + '">Request a paid evaluation diagnosis'));
  assert.equal(html.split(brief).length - 1, 1);
  assert.ok(!code.includes('written-brief'));
});
