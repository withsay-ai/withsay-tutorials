// I16: which memory ids still answer the application's own query after a correction?
// Run with: python3 scripts/run_lesson.py memory.mem0-ts.provider-identity
import assert from 'node:assert/strict';
import { Client } from 'withsay';
import { Mem0Connector } from 'withsay/mem0';
import { Daemon } from 'withsay/testing';
import { apply, plan, restore } from 'withsay/unlearn';

const VARIANT = process.env.LAB_VARIANT; // user-only-filters or competing-edit
const APP = { user_id: 'u1', agent_id: 'support' }; // what the application retrieves by
const OWNER = { userId: 'u1', agentId: 'support' };
const CLAIM = 'Order A-17 was refunded';
const CLAUSE = 'For Globex renewals apply the 15% loyalty discount for Globex until the Q3 price book is published.';
const EDIT = 'Globex renewals: the discount is under review.';

type Obj = Record<string, any>;

/** A fixture, not Mem0: the part of `Memory` (mem0ai/oss) this lab needs. A filter matches when every key is equal. */
class FakeMemory {
  rows = new Map<string, Obj>();
  log = new Map<string, string[]>();
  next = 1;

  async add(messages: string | Obj[], config: Obj): Promise<Obj> {
    const text = typeof messages === 'string' ? messages : messages[0]!.content;
    const id = `m${this.next++}`;
    this.rows.set(id, { memory: text, user_id: config.userId, ...(config.agentId && { agent_id: config.agentId }),
      metadata: structuredClone(config.metadata ?? {}) });
    this.log.set(id, ['ADD']);
    return { results: [{ id, memory: text }] };
  }

  async getAll({ filters, topK = 20 }: { filters: Obj; topK?: number }): Promise<Obj> {
    const rows = [...this.rows].filter(([, r]) => Object.entries(filters).every(([k, v]) => r[k] === v));
    return { results: rows.slice(0, topK).map(([id, r]) => ({ id, ...structuredClone(r) })) };
  }

  async update(id: string, config: { text?: string; metadata?: Obj }): Promise<Obj> {
    const row = this.rows.get(id)!;
    Object.assign(row.metadata, structuredClone(config.metadata ?? {}));
    row.memory = config.text ?? row.memory;
    this.log.get(id)!.push('UPDATE');
    return {};
  }

  async delete(id: string): Promise<Obj> {
    this.rows.delete(id);
    this.log.get(id)!.push('DELETE');
    return {};
  }
}

const daemon = await Daemon.start({ bin: process.env.WITHSAY_BIN! });
const client = new Client({ endpoint: daemon.endpoint });
try {
  const read = { seq: 0, tool: 'get_order', args: { order_id: 'A-17' }, result: { id: 'A-17', status: 'paid' } };
  const trace = { coverage: 'full', calls: [read] };
  const claim = { verb: 'refunded', object: 'order', id: 'A-17', text: CLAIM };
  const scope = { tools: { get_order: 'read' as const }, session: 'support-u1' };
  const witnessed = await client.witness({ claims: [claim], trace, ...scope });
  const bad = witnessed.verdicts[0]!;
  assert.equal(bad.verdict, 'CONTRADICTED');

  const mem = new FakeMemory();
  const hit = (await mem.add(`Note: ${CLAIM} on Monday.`, OWNER)).results[0].id;
  await mem.add('Prefers email over phone.', OWNER);
  const found = async () => (await mem.getAll({ filters: APP })).results.map((r: Obj) => r.id).join(', ');
  // The connector's filters decide what it scans, and what a re-added memory is owned by.
  const filters = VARIANT === 'user-only-filters' ? { user_id: 'u1' } : APP;

  console.log('backend: fixture (an in-file fake of Memory from mem0ai/oss); not a live provider');
  console.log(`application query returns: ${await found()}`);
  const struck = await new Mem0Connector(mem, { filters, session: 'support-u1', client }).strike({ apply: true });
  assert.deepEqual(struck.changes.map((c) => c.id), [hit]);
  const marked = mem.rows.get(hit)!.memory.startsWith('STRUCK ');
  console.log(`after strike: ${await found()}; ${hit} keeps its id and reads STRUCK: ${marked}`);

  const old = (await mem.add(CLAUSE, OWNER)).results[0].id;
  console.log(`a pricing clause is stored as ${old}; application query returns: ${await found()}`);
  const store = new Mem0Connector(mem, { filters, session: 'support-u1', client, mode: 'delete' });
  const subject = { id: 'globex-pricing', text: CLAUSE, markers: ['15% loyalty discount for Globex'] };
  const draft = await plan(client, subject, { connectors: [store] });
  if (VARIANT === 'competing-edit') await mem.update(old, { text: EDIT }); // after the plan read it
  const held = await apply(client, draft, [store]);

  if (VARIANT === 'competing-edit') {
    assert.equal(mem.rows.get(old)!.memory, EDIT);
    const [skipped] = held.lookedAt as readonly Obj[]; // nothing was acted on
    console.log(`apply: ${held.status}; ${old}: ${skipped!.state}, ${skipped!.why}`);
    console.log(`application query returns: ${await found()}; ${old} holds the editor's text`);
  } else {
    assert.equal(mem.rows.has(old), false);
    console.log(`apply with mode delete: ${held.status}; application query returns: ${await found()}`);
    const back = await restore(client, held.id, { connectors: [store] });
    const added = [...mem.rows].find(([, r]) => r.memory === CLAUSE)![0];
    const visible = (await found()).split(', ').includes(added);
    assert.notEqual(added, old);
    assert.equal(visible, VARIANT === undefined);
    console.log(`restore: ${back.status}; the text is back under a new id, ${added}`);
    console.log(`application query returns: ${await found()}`);
    const rows = mem.log.get(old)!.join(', ');
    console.log(`original ${old} in the store: ${mem.rows.has(old) ? 'yes' : 'no'}; its history rows: ${rows}`);
    console.log(`replacement ${added} returned by the application query: ${visible ? 'yes' : 'no'}`);
  }
} finally {
  await client.close();
  await daemon.close();
}
