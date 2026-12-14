// A12: one note and two Mem0 scopes; the write to the second scope lands, then its reply is lost.
//
// The interrupted action is `unknown`: restore leaves it alone until `reconcile` reads the store. The memory is a
// fixture.
// Run with: python3 scripts/run_lesson.py application-flows.mem0-ts.interrupted-scope
import assert from 'node:assert/strict';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Client } from 'withsay';
import { Mem0Connector } from 'withsay/mem0';
import { retrievalRoute } from 'withsay/revocation';
import { Daemon } from 'withsay/testing';
import * as U from 'withsay/unlearn';

const VARIANT = process.env.LAB_VARIANT; // lost-before-write or no-interruption

const MARKER = 'Initech pilot price of 12 dollars per seat';
const FACT = `We quote the ${MARKER}.`;
const HOURS = 'Support is open 9am to 5pm on weekdays.';
const SCOPES = ['support', 'sales'];

// The slice of Mem0's `Memory` the connector uses. One `update` of the sales scope can be cut off.
const rows = new Map<string, { memory: string; user_id: string; metadata: Record<string, unknown> }>();
for (const user of SCOPES) {
  rows.set(`${user}-price`, { memory: FACT, user_id: user, metadata: {} });
  rows.set(`${user}-hours`, { memory: HOURS, user_id: user, metadata: {} });
}
let cut = VARIANT !== 'no-interruption';
let writes = 0;
const inScope = (user: string) => [...rows].filter(([, r]) => r.user_id === user)
  .map(([id, r]) => ({ id, memory: r.memory, metadata: structuredClone(r.metadata) }));
const memory = {
  async getAll(config: any) { return { results: inScope(config.filters.user_id) }; },
  async search(_query: string, config: any) { return { results: inScope(config.filters.user_id) }; },
  async update(id: string, config: any) {
    const row = rows.get(id)!;
    const interrupted = cut && row.user_id === 'sales';
    if (row.user_id === 'sales') writes += 1;
    if (interrupted) cut = false;
    if (interrupted && VARIANT === 'lost-before-write') throw new Error('connection reset before the write');
    row.memory = config.text ?? row.memory;
    Object.assign(row.metadata, structuredClone(config.metadata ?? {}));
    if (interrupted) throw new Error('connection reset after the write');
    return {};
  },
  async add() { throw new Error('not used'); },
  async delete() { throw new Error('not used'); },
  async history() { return []; },
};

const held = (user: string) => rows.get(`${user}-price`)!.memory.startsWith('[withheld ');

const daemon = await Daemon.start();
const client = new Client({ endpoint: daemon.endpoint });
try {
  const work = join(daemon.root, 'w');
  const note = join(work, 'notes', 'initech.md');
  mkdirSync(join(work, 'notes'), { recursive: true });
  writeFileSync(note, `${FACT}\n${HOURS}\n`);
  const connectors = SCOPES.map((user) => new Mem0Connector(memory, { filters: { user_id: user }, session: 'lab', client }));
  // The daemon's record of the withholding: one row per action, failed ones included.
  const report = async (when: string, id: string) => {
    const manifest = (await U.show(client, id)) as any;
    console.log(`${when}: ${manifest.state}`);
    for (const a of manifest.actions) console.log(`  ${a.channel}: ${a.state}`);
  };

  const plan = await U.plan(client, { id: 'initech-price', text: FACT, markers: [MARKER] },
    { connectors, paths: ['notes/**'], recovery: true });
  const applied = await U.apply(client, plan, connectors, { operationId: 'lab-op-1' });
  await report('after apply', applied.id);
  console.log(`stores hold the placeholder: support ${held('support')}, sales ${held('sales')}`);

  const before = writes;
  const again = await U.apply(client, plan, connectors, { operationId: 'lab-op-1' });
  console.log(`same operation again: replayed ${again.replayed}, writes to sales ${writes - before}`);
  console.log(`references to keep: withholding ${applied.id}, operation lab-op-1`);

  // Each scope gets its own route and its own control.
  for (const user of SCOPES) {
    const route = await retrievalRoute(`store:mem0:${user}`, async () => inScope(user), ['price', 'hours'],
      { id: (r: any) => r.id, text: (r: any) => r.memory, complete: true });
    const checked = await U.verify(client, applied.id,
      { routes: [route], control: { source: { id: 'support-hours', text: HOURS }, markers: ['Support is open 9am to 5pm'] } });
    const seen = checked.routes.find((r: any) => r.name === `store:mem0:${user}`) as any;
    console.log(`verify ${user}: ${seen.rule}, control ${seen.control.rule}`);
  }

  const restore = async () => {
    const restored = await U.restore(client, applied.id, { connectors });
    console.log(`restore answered: ${restored.status}`);
    await report('after restore', applied.id);
    console.log(`note back: ${readFileSync(note, 'utf8').includes(MARKER)}`);
    console.log(`price back: support ${rows.get('support-price')!.memory === FACT}, `
      + `sales ${rows.get('sales-price')!.memory === FACT}`);
    console.log(`sales holds the placeholder: ${held('sales')}`);
    return restored.status;
  };

  if (await restore() !== 'restored') {
    const sent = writes;
    const settled = await U.reconcile(client, applied.id, connectors);
    console.log(`reconcile: ${settled.status}, writes to sales ${writes - sent}`);
    console.log(`sales holds the placeholder: ${held('sales')}`);
    assert.equal(writes - sent, VARIANT === 'lost-before-write' ? 1 : 0, 'only a write that never landed is sent again');
    assert.equal(await restore(), 'restored');
  }

  assert.equal(rows.get('sales-price')!.memory, FACT, 'the price is back in sales');
} finally {
  await client.close();
  await daemon.close();
}
