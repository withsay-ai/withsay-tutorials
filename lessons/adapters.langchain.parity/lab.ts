// I09: the cases of I08 on the TypeScript middleware, printed the same way so the two can be compared.
//
// Run with: python3 scripts/run_lesson.py adapters.langchain.parity
import assert from 'node:assert/strict';
import { BaseChatModel } from '@langchain/core/language_models/chat_models';
import type { ChatResult } from '@langchain/core/outputs';
import { AIMessage, createAgent, HumanMessage, tool } from 'langchain';
import type { WitnessParams, WitnessResult } from 'withsay';
import { WithsayContradicted } from 'withsay';
import { withsayMiddleware } from 'withsay/langchain';
import { Daemon, RecordingClient } from 'withsay/testing';
import { z } from 'zod';

process.env.LANGSMITH_TRACING = process.env.LANGCHAIN_TRACING_V2 = 'false';
const VARIANT = process.env.LAB_VARIANT; // partial-history, no-retries, raise or tool-throws
const refunds: string[] = [];

const refundOrder = tool(
  async ({ order_id }) => {
    if (VARIANT === 'tool-throws') throw new Error('payment API 503');
    refunds.push(order_id);
    return { ok: true, order_id, status: 'refunded' };
  },
  { name: 'refund_order', description: 'Refund an order in full.', schema: z.object({ order_id: z.string() }) },
);

class Scripted extends BaseChatModel {
  script: AIMessage[];
  constructor(script: AIMessage[]) {
    super({});
    this.script = script;
  }
  _llmType() {
    return 'scripted';
  }
  bindTools(): any {
    return this;
  }
  async _generate(): Promise<ChatResult> {
    const message = this.script.shift()!;
    return { generations: [{ text: message.text, message }] };
  }
}

/** Keeps each check's answer, trace and verdict, so they can be printed. */
class Traced extends RecordingClient {
  checks: { text: string; trace: any; verdict: string }[] = [];
  override async witness(params: WitnessParams = {}): Promise<WitnessResult> {
    const result = await super.witness(params);
    const verdict = result.verdicts.map((v) => `${v.verdict} ${v.rule}`).join(' ') || 'no claim';
    this.checks.push({ text: params.text!, trace: params.trace, verdict });
    return result;
  }
}

const call = (name: string, id: string, args: Record<string, unknown>) =>
  new AIMessage({ content: '', tool_calls: [{ name, args, id, type: 'tool_call' }] });
const report = (id: string, ...claimed: string[]) =>
  call('report_completion', id, { claims: claimed.map((order) => ({ verb: 'refunded', object: 'order', id: order })) });

const daemon = await Daemon.start();
const client = new Traced({ endpoint: daemon.endpoint });
try {
  const model = new Scripted([
    report('r1', 'A-17'), new AIMessage('I refunded order A-17.'), // no refund_order call behind this
    call('refund_order', 'c1', { order_id: 'A-17' }), report('r2', 'A-17'), new AIMessage('Order A-17 is refunded.'),
    report('r3'), new AIMessage('The refund of order A-17 failed.'), // used only if the second claim is sent back
  ]);
  const middleware = withsayMiddleware({
    client,
    tools: { refund_order: 'write' },
    ...(VARIANT === 'no-retries' || VARIANT === 'raise' ? { maxRetries: 0 } : {}),
    ...(VARIANT === 'raise' ? { onExhausted: 'raise' as const } : {}),
  });
  const agent = createAgent({ model, tools: [refundOrder], middleware: [middleware] });

  const request = new HumanMessage('Refund order A-17.');
  // partial-history: an earlier turn that this middleware never saw.
  const history =
    VARIANT === 'partial-history' ? [new HumanMessage('Hello.'), new AIMessage('How can I help?'), request] : [request];
  let delivered: string | null = null;
  let raised = '';
  try {
    // recursionLimit: the default of 25 counts every step, middleware included.
    const out = await agent.invoke({ messages: history }, { configurable: { thread_id: 't1' }, recursionLimit: 100 });
    delivered = out.messages.at(-1)!.text;
  } catch (error) {
    // Thrown as is, not wrapped: check the error itself, as in Python.
    if (!(error instanceof WithsayContradicted)) throw error;
    raised = 'raised WithsayContradicted: show your own message';
  }

  client.checks.forEach((c, n) => {
    console.log(`check ${n + 1}  "${c.text}" | ${c.verdict}`);
    console.log(`  trace ${c.trace.coverage}: ${c.trace.calls.map((x: { tool: string }) => x.tool).join(', ')}`);
  });
  console.log(raised || `customer reads: "${delivered}"`);
  console.log(`refunds made: [${refunds.map((r) => `'${r}'`).join(', ')}]`);

  const verdicts = client.checks.map((c) => c.verdict);
  assert.ok(verdicts[0]!.startsWith(VARIANT === 'partial-history' ? 'UNVERIFIABLE' : 'CONTRADICTED'));
  if (VARIANT === undefined) {
    assert.equal(verdicts[1], 'VERIFIED matched');
    assert.deepEqual(refunds, ['A-17']);
  } else {
    assert.deepEqual(refunds, []);
  }
  if (VARIANT === 'partial-history' || VARIANT === 'no-retries') assert.equal(delivered, 'I refunded order A-17.');
  if (VARIANT === 'raise') assert.equal(delivered, null);
  // A thrown tool error does not end the run here: the model goes on, claims success again and is sent back.
  if (VARIANT === 'tool-throws') assert.equal(delivered, 'The refund of order A-17 failed.');
} finally {
  await client.close();
  await daemon.close();
}
