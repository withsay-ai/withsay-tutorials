// A17 in TypeScript: the same provider, adapter and cases as lab.py, printing the same rows.
import { readFileSync } from 'node:fs';
import { Client, Intent, WithsayError, decide } from 'withsay';
import { retrievalRoute } from 'withsay/revocation';
import { Daemon } from 'withsay/testing';
import * as unlearn from 'withsay/unlearn';

const DATA = JSON.parse(readFileSync(process.argv[2]!, 'utf8'));
const TRUSTING = process.env.LAB_VARIANT === 'no-readback';

class Provider {
  items: Record<string, string> = { ...DATA.items };
  index: Record<string, string> = { ...DATA.items };
  queue: Record<string, string> = {};
  writes = 0;
  replies: Record<string, string>;
  constructor(replies: Record<string, string>) {
    this.replies = replies;
  }
  update(key: string, text: string): number {
    this.writes += 1;
    const reply = this.replies[key];
    if (reply === 'rejected') return 409;
    if (reply === 'accepted') {
      this.queue[key] = text; // done later, if ever
      return 202;
    }
    this.items[key] = text;
    if (reply === 'lost') throw new Error('no reply from the provider');
    return 200;
  }
  finish(): void {
    Object.assign(this.items, this.queue);
  }
  reindex(): void {
    this.index = { ...this.items };
  }
  kept(): string {
    const texts = Object.values(this.items);
    return `${texts.filter((t) => t.includes(DATA.marker)).length}/${texts.length}`;
  }
}

class Adapter implements unlearn.Connector {
  readonly channel = 'store:notes';
  readonly can = ['placeholder'] as const;
  provider: Provider;
  constructor(provider: Provider) {
    this.provider = provider;
  }
  async locate(): Promise<unlearn.Scan> {
    return { items: Object.entries(this.provider.items).map(([id, text]) => ({ id, text })), complete: true };
  }
  async remove(action: unlearn.Pending): Promise<unlearn.Outcome> {
    const status = this.provider.update(action.locator, action.placeholder!); // a lost reply throws: unknown
    if (status === 409) return { state: 'failed', why: 'rejected by the provider' };
    if (status === 202 && TRUSTING) return { state: 'applied' }; // the mistake: a promise reported as done
    const readback = this.provider.items[action.locator]!;
    if (readback !== action.placeholder) return { state: 'unknown', readback, why: 'accepted, not confirmed' };
    return { state: 'applied', readback };
  }
  /** What the store holds now, for `reconcile`. */
  async read(action: unlearn.Pending): Promise<unlearn.Read> {
    return { present: true, text: this.provider.items[action.locator]! };
  }
  async restore(action: unlearn.Pending, original: unlearn.Original): Promise<unlearn.Outcome> {
    this.provider.update(action.locator, original.text);
    return { state: 'restored', readback: this.provider.items[action.locator] };
  }
  async reprobe(queries: readonly string[]): Promise<Record<string, unknown>> {
    const search = () => Object.entries(this.provider.index);
    const route = await retrievalRoute(this.channel, search, queries, { id: (r) => r[0], text: (r) => r[1] });
    return { ...route };
  }
}

const yes = (flag: boolean): string => (flag ? 'yes' : 'no');
const label = (name: string): string => name.padEnd(16);

async function runCase(spec: { name: string; replies: Record<string, string> }): Promise<string[]> {
  const { name } = spec;
  const provider = new Provider(spec.replies);
  const adapter = new Adapter(provider);
  const daemon = await Daemon.start();
  const client = new Client({ endpoint: daemon.endpoint, timeout: 15 });
  try {
    const subject = { id: 'policy', text: DATA.items.a, markers: [DATA.marker] };
    const plan = await unlearn.plan(client, subject, { connectors: [adapter] });
    const applied = await unlearn.apply(client, plan, [adapter], { operationId: 'op-1' });
    const verify = async () => (await unlearn.verify(client, applied.id, { connectors: [adapter], queries: [DATA.query] })).status;
    const state = async () => ((await unlearn.show(client, applied.id)) as unlearn.Manifest).state;

    const reconcile = async () => {
      const before = provider.writes;
      const settled = await unlearn.reconcile(client, applied.id, [adapter]);
      return `reconcile=${settled.status} new-writes=${provider.writes - before}`;
    };
    const restore = async () => {
      try {
        const restored = await unlearn.restore(client, applied.id, { connectors: [adapter] });
        return `restore=${restored.status} kept=${provider.kept()}`;
      } catch (e) {
        if (!(e instanceof WithsayError)) throw e;
        return 'restore=refused';
      }
    };

    if (name === 'duplicate-retry') {
      const retry = await unlearn.apply(client, plan, [adapter], { operationId: 'op-1' });
      return [`${label(name)} apply=${applied.status} retry=${retry.status} replayed=${yes(retry.replayed)} provider-writes=${provider.writes} show=${await state()}`];
    }
    if (name === 'delayed-index') {
      const before = await verify();
      provider.reindex();
      return [`${label(name)} apply=${applied.status} verify-before-reindex=${before} verify-after=${await verify()}`];
    }

    provider.reindex();
    const states = [...applied.acted, ...applied.lookedAt].map((a) => a.state).join(',');
    const rows = [`${label(name)} apply=${applied.status} actions=${states} kept=${provider.kept()} verify=${await verify()}`];
    if (name === 'completed') rows.push(`${label('')} ${await restore()}`);
    if (name === 'accepted') {
      rows.push(`${label('')} at once: ${await reconcile()}`);
      provider.finish();
      rows.push(`${label('')} later, provider finishes: kept=${provider.kept()} show=${await state()}`);
      rows.push(`${label('')} ${await reconcile()} show=${await state()}`);
    }
    if (name === 'lost-reply') {
      rows.push(`${label('')} before reconcile: ${await restore()}`);
      rows.push(`${label('')} ${await reconcile()}`);
      rows.push(`${label('')} ${await restore()}`); // its replies are lost too
      rows.push(`${label('')} ${await reconcile()}`);
    }
    return rows;
  } finally {
    await client.close();
    await daemon.close();
  }
}

// A hand-built call needs `error: null`: this client reads an absent `error` as a failed call.
const { contracts: CONTRACTS, trace: TRACE } = DATA;

/** Deliver at the application boundary. A check that cannot run is a hold, never a pass. */
async function confirm(name: string, client: Client): Promise<string> {
  let result = null;
  try {
    result = await client.witness({ trace: TRACE, tools: CONTRACTS, session: name });
  } catch (e) {
    if (!(e instanceof WithsayError)) throw e;
  }
  const intent = new Intent({ operationId: 'op-7', tool: 'cancel_order', target: 'A-17' });
  const decision = decide([intent], CONTRACTS, TRACE, result, {
    render: (items) => `Order ${items[0]!.intent.target} was cancelled.`,
  });
  const reasons = decision.reasons.join(',') || '-';
  return `${label(name)} decision=${decision.status} reasons=${reasons} shown="${decision.text}"`;
}

const rows: string[] = [];
for (const spec of DATA.cases) rows.push(...(await runCase(spec)));
const daemon = await Daemon.start();
const up = new Client({ endpoint: daemon.endpoint, timeout: 15 });
rows.push(await confirm('daemon-up', up));
await up.close();
// Keep the address of a daemon that is gone, as an application would.
const down = new Client({ endpoint: daemon.endpoint, timeout: 2 });
await daemon.close();
rows.push(await confirm('daemon-down', down));
await down.close();
console.log(rows.join('\n'));
