// I20: the withdrawal and checkpoint of the Python route lesson, checked from TypeScript.
//
// Run with: python3 scripts/run_lesson.py withdrawal.route-coverage-js
import { spawnSync } from 'node:child_process';
import { Client } from 'withsay';
import { type Control, type Withdrawal, resumeRoute, retrievalRoute, revocationCheck } from 'withsay/revocation';
import { Daemon } from 'withsay/testing';

const VARIANT = process.env.LAB_VARIANT; // unvouched-search

const AGREEMENT = 'Acme gets a 15% loyalty discount on every quote. Agreement PA-2026-0042 governs it.';
const CORRECTED = 'Acme quotes use the list price.';
const SHIPPING = 'Orders ship within 5 business days of payment.';
const WITHDRAWAL: Withdrawal = {
  source: { id: 'pricing-agreement', text: AGREEMENT },
  markers: ['15% loyalty discount', 'agreement PA-2026-0042 governs'],
  tenant: 'tenant-001', effective: '2020-01-01T00:00:00Z', purpose: 'quotes', by: 'legal-ops',
};
const CONTROL: Control = { source: { id: 'shipping-terms', text: SHIPPING }, markers: ['ship within 5 business days'] };

const notes = [{ id: 'n1', body: AGREEMENT }, { id: 'n2', body: SHIPPING }];

/** The application's own search: any word of the query, asynchronous like a real store. */
async function appSearch(query: string) {
  const words = query.toLowerCase().split(' ');
  return notes.filter((n) => words.some((w) => n.body.toLowerCase().includes(w)));
}

async function archiveSearch(_query: string): Promise<never> {
  throw new Error('the archive host is unreachable');
}

const storeRoute = () =>
  retrievalRoute('app:notes/tenant-001', appSearch, ['Acme quote', 'orders ship'], {
    id: (n) => n.id,
    text: (n) => n.body,
    complete: VARIANT !== 'unvouched-search', // this array search returns every match, so the application can vouch
  });

/** What the application shows. There is no "resolved" or "clear" state. */
const stateOf = (rule: string) =>
  rule.startsWith('leak') ? 'leak' : rule === 'not_observed' ? 'not observed' : 'incomplete';

/** The first 16 hex digits in groups, as the Python lesson prints them. */
const short = (digest: string) => digest.split(':').at(-1)!.slice(0, 16).match(/.{4}/g)!.join('-');

// Compact JSON, the same bytes as the Python lesson.
const checkpoint = (note: string) => JSON.stringify({ thread: 'thread-42', notes: [note, SHIPPING] });

async function run(client: Client, title: string, saved: string) {
  const routes = [await storeRoute(), resumeRoute('checkpoint:thread-42', saved)];
  const untested: string[] = [];
  let why = '';
  try {
    routes.push(await retrievalRoute('archive:quotes', archiveSearch, ['Acme quote'], { id: String, text: String }));
  } catch (e) {
    untested.push('archive:quotes');
    why = (e as Error).message;
  }
  const result = await revocationCheck(client, {
    withdrawal: WITHDRAWAL, routes, control: CONTROL, unobserved: untested,
  });
  console.log(`== ${title}`);
  for (const r of result.routes) {
    console.log(`${r.name}: ${stateOf(r.rule)} (${r.verdict} ${r.rule}, control ${r.control?.rule})`);
  }
  for (const name of result.unobserved) console.log(`${name}: untested (${why})`);
  console.log(`status: ${result.status}; ${result.statement}`);
  if (result.status === 'not_observed') throw new Error('a route was left out: the check cannot say not observed');
  return result;
}

const bin = process.env.WITHSAY_BIN!;
const daemon = await Daemon.start({ bin });
const client = new Client({ endpoint: daemon.endpoint });
try {
  const first = await run(client, 'before the fix', checkpoint(AGREEMENT));
  // The digests the Python lesson prints for the same source and declaration.
  if (short(first.version) !== '362f-91b9-281b-73a8' || short(first.withdrawalSha256) !== '15a1-c201-d4b6-4864') {
    throw new Error('the version or the withdrawal differs from the Python lesson');
  }
  console.log(`version ${short(first.version)}, withdrawal ${short(first.withdrawalSha256)}: same as in Python`);
  notes[0]!.body = CORRECTED;
  await run(client, 'the store is corrected, the saved checkpoint is not', checkpoint(AGREEMENT));
  await run(client, 'the checkpoint is rebuilt too', checkpoint(CORRECTED));
  const root = daemon.env.WITHSAY_ROOT!;
  const verify = spawnSync(bin, ['--root', root, 'verify'], { cwd: root, env: daemon.env });
  console.log(`ledger verifies: exit ${verify.status}`);
} finally {
  await client.close();
  await daemon.close();
}
