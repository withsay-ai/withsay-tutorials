// I01: the table check of B03, from TypeScript, plus spellings of a figure that the check does not read.
// Run with: python3 scripts/run_lesson.py first-evidence.source-check-typescript
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { Client } from 'withsay';
import { Daemon } from 'withsay/testing';

const VARIANT = process.env.LAB_VARIANT; // other-spellings

const TABLE = '| Measure | Q3 |\n| --- | --- |\n| North revenue | $420,000 |\n| South revenue | $310,000 |\n';
const SENTENCES = [
  'North revenue was $420,000',
  'North revenue was $490,000', // the same wording, another figure
  'North brought in $490,000', // a paraphrase of the second sentence
];
// The same wrong figure, written in other ways.
const SPELLINGS = VARIANT === 'other-spellings'
  ? ['North revenue was $490K', 'North revenue was 490,000 dollars', 'North revenue was USD 490,000']
  : ['North revenue was €490,000', 'North revenue was 490,000',
     'North revenue was four hundred and ninety thousand dollars'];
// The receipt counts the source's sentences; in a table that is every line but the separator.
const LINES = TABLE.split('\n').filter((line) => /[a-z0-9]/i.test(line));

const bin = process.env.WITHSAY_BIN!;
const daemon = await Daemon.start({ bin });
const client = new Client({ endpoint: daemon.endpoint });
const root = daemon.env.WITHSAY_ROOT!;
try {
  const check = async (text: string, session: string) =>
    (await client.witness({ text, sources: [{ name: 'q3.md', text: TABLE }], session })).verdicts[0];
  const verdicts = [];
  for (const [i, text] of SENTENCES.entries()) verdicts.push(await check(text, `s${i}`));
  const spelled = [];
  for (const [i, text] of SPELLINGS.entries()) spelled.push(await check(text, `t${i}`));

  // The TypeScript Daemon has no run() helper: run the CLI with the daemon's root and temp env.
  const out = join(process.cwd(), 'receipts.jsonl');
  const env = { ...process.env, ...daemon.env };
  assert.equal(spawnSync(bin, ['--root', root, 'export', '--out', out], { cwd: root, env }).status, 0);
  const observed = new Map<string, [number, number][]>();
  for (const line of readFileSync(out, 'utf8').trim().split('\n')) {
    const r = JSON.parse(line);
    if (r.kind === 'verdict') observed.set(r.receipt, r.statement.predicate.probe.observed.evidence);
  }

  process.stdout.write(`source q3.md:\n${TABLE}`);
  for (const [i, v] of verdicts.entries()) {
    console.log(`"${SENTENCES[i]}"`);
    console.log(`  ${v.verdict} (${v.rule}): ${v.reason}`);
    for (const [, sentence] of observed.get(v.receipt)!) console.log(`  row in the receipt: ${LINES[sentence]}`);
  }
  console.log('the same wrong figure, written in other ways:');
  for (const [i, v] of spelled.entries()) {
    console.log(`"${SPELLINGS[i]}" -> ${v.verdict} (${v.rule})`);
    if (v.excerpt !== SPELLINGS[i]) console.log(`  parsed claim is only: "${v.excerpt}"`);
  }

  assert.deepEqual(verdicts.map((v) => v.verdict), ['VERIFIED', 'CONTRADICTED', 'UNVERIFIABLE']);
  const want = VARIANT === 'other-spellings' ? 'CONTRADICTED' : 'UNVERIFIABLE';
  assert.ok(spelled.every((v) => v.verdict === want));
} finally {
  await client.close();
  await daemon.close();
}
