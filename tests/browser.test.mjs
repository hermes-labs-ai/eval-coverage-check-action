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
const {compact, synthetic, parseInput, audit, EXAMPLE} = vm.runInNewContext(
  core + generator + '\n({compact, synthetic, parseInput, audit, EXAMPLE})', {TextEncoder});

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
  const pin = '718ff60ce8e392c64dfe45cf3258451811e42604'; // v0.3.0
  const root = 'hermes-labs-ai/eval-coverage-check-action';
  assert.ok(readme.includes(`uses: ${root}@${pin} # v0.3.0`));
  assert.ok(code.includes(`uses: ${root}/replay@${pin}\n`));
});
