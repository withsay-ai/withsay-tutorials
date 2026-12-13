// I03: a write while the check cannot finish, with each setting spelled out, and the error types compared.
// Run with: python3 scripts/run_lesson.py first-evidence.incomplete-write-typescript
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Client, WithsayError } from 'withsay';
import { Mem0Connector } from 'withsay/mem0';
import { Daemon } from 'withsay/testing';
import * as U from 'withsay/unlearn';

const VARIANT = process.env.LAB_VARIANT; // daemon-stopped

const MARKER = '15% loyalty discount for Globex';
const CLAUSE = `For Globex renewals apply the ${MARKER} until the Q3 price book is published.`;
const REPEAT = `Globex gets the ${MARKER} on renewal.`;
const SETTINGS = [{}, { onIncomplete: 'stop' }, { strict: true }, { strict: true, onIncomplete: 'stop' }] as const;

async function write(client: Client, settings: (typeof SETTINGS)[number], why = false): Promise<string> {
  // Stands for Memory of mem0ai/oss: it only counts what reaches the store.
  const memory = { added: 0, async add() { this.added += 1; return { results: [] }; } };
  const store = new Mem0Connector(memory as never,
    { filters: { userId: 'u1' }, session: 'lesson', client, ...settings });
  const shown = Object.entries(settings).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join(', ') || 'default';
  let outcome = 'written';
  let reason = '';
  try {
    await store.add([{ role: 'user', content: REPEAT }], { userId: 'u1' });
  } catch (e) {
    if (!(e instanceof WithsayError)) throw e;
    outcome = `held, ${e.constructor.name} (${e.code})`;
    reason = 'why' in e ? String(e.why) : '';
  }
  console.log(`  write with ${shown}: ${outcome}; ${memory.added} reached the store`);
  // A reason from a stopped daemon holds a temporary path, so it is printed for the cut check only.
  if (why && reason) console.log(`    why: ${reason}`);
  return outcome;
}

const daemon = await Daemon.start({ bin: process.env.WITHSAY_BIN! });
const client = new Client({ endpoint: daemon.endpoint });
let stopped = false;
try {
  writeFileSync(join(daemon.env.WITHSAY_ROOT!, 'notes.md'), `- ${CLAUSE}\n`);
  const subject = { id: 'globex-pricing', text: CLAUSE, markers: [MARKER] };
  await U.apply(client, await U.plan(client, subject, { paths: ['notes.md'] }));
  const got: string[] = [];
  if (VARIANT === 'daemon-stopped') {
    await daemon.close();
    stopped = true;
    console.log('the daemon is stopped');
    const dead = new Client({ endpoint: daemon.endpoint });
    for (const s of SETTINGS) got.push(await write(dead, s));
    await dead.close();
    assert.deepEqual(got, ['written', 'held, WithsayIncomplete (incomplete_check)',
      'held, WithsayUnavailable (unavailable)', 'held, WithsayUnavailable (unavailable)']);
  } else {
    // The key folder is temporary. Another salt means the guard can no longer match the withheld clause.
    const salt = join(daemon.env.WITHSAY_KEY_DIR!, 'withheld.salt');
    const kept = readFileSync(salt);
    writeFileSync(salt, Buffer.from(Array.from({ length: 32 }, (_, i) => i)));
    console.log('the salt file is replaced:');
    for (const s of SETTINGS) got.push(await write(client, s, true));
    assert.deepEqual(got, ['written', 'held, WithsayIncomplete (incomplete_check)',
      'written', 'held, WithsayIncomplete (incomplete_check)']);
    writeFileSync(salt, kept);
    console.log('the salt file is put back, then retry:');
    for (const s of SETTINGS) assert.equal(await write(client, s), 'held, WithsayStruck (struck)');
  }
} finally {
  await client.close();
  if (!stopped) await daemon.close();
}
