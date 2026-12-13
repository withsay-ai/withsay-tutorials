// I05: the TypeScript side of I04. A customer authorized A-17 and the model calls the tool with A-170.
//
// Run with: python3 scripts/run_lesson.py actions.protected.wrong-target-typescript
import assert from 'node:assert/strict';
import { Agent, setTracingDisabled, tool } from '@openai/agents';
import { assistantMessage, functionCall, ScriptedModel } from '@openai/agents/testing';
import type { Client } from 'withsay';
import { Intent } from 'withsay';
import { reportCompletion, runProtected, toolError } from 'withsay/openai-agents';
import { Daemon, RecordingClient } from 'withsay/testing';
import { z } from 'zod';

const VARIANT = process.env.LAB_VARIANT; // pending-result, no-report or rejected-tool
setTracingDisabled(true);

/** Lists are printed as Python prints them, so the output can be compared with I04 line by line. */
const list = (values: readonly string[]) => `[${values.map((v) => `'${v}'`).join(', ')}]`;

async function trial(client: Client, target: string) {
  const effects: string[] = [];
  const cancel = tool({
    name: 'cancel',
    description: 'Cancel an order.',
    parameters: z.object({ order_id: z.string() }),
    errorFunction: toolError,
    execute: async ({ order_id }) => {
      if (VARIANT === 'rejected-tool') throw new Error('the order system refused the cancellation');
      effects.push(order_id);
      return VARIANT === 'pending-result' ? '{"status":"pending"}' : '{"status":"cancelled"}';
    },
  });
  const claim = { verb: 'cancelled', object: 'order', id: 'A-17', tool: 'cancel' };
  const steps = [[functionCall('cancel', { order_id: target }, { callId: 'c' })]];
  if (VARIANT !== 'no-report') steps.push([functionCall('report_completion', { claims: [claim] }, { callId: 'r' })]);
  const agent = new Agent({
    name: 'Support',
    tools: [cancel, reportCompletion],
    model: new ScriptedModel([...steps, [assistantMessage('Done!')]]),
  });
  const decision = await runProtected(agent, 'Cancel A-17', {
    client,
    maxRetries: 0,
    intents: [new Intent({ operationId: `demo-${target}`, tool: 'cancel', target: 'A-17' })],
    // The wire keys are the same as in Python: id_arg and done, not idArg.
    contracts: {
      cancel: {
        effect: 'write',
        id_arg: 'order_id',
        done: { path: 'status', equals: ['cancelled'] },
        pending: { path: 'status', equals: ['pending'] },
      },
    },
    render: (items) => `Cancelled ${items[0]!.intent.target}`,
  });
  console.log(`${decision.status} ${list(effects)} ${decision.text}`);
  if (VARIANT) console.log(`  reasons: ${decision.reasons.join(', ')} | state: ${decision.items[0]!.state}`);
  return { decision, effects };
}

const daemon = await Daemon.start();
const client = new RecordingClient({ endpoint: daemon.endpoint });
try {
  const right = await trial(client, 'A-17'); // the accepted success control, unless a variant changes it
  const wrong = await trial(client, 'A-170');
  // The tool never runs on an order nobody authorized, and the model's "Done!" is never what the customer reads.
  assert.deepEqual(wrong.effects, []);
  assert.equal(wrong.decision.status, 'hold');
  assert.ok(![right.decision.text, wrong.decision.text].includes('Done!'));
  const success = right.decision.status === 'deliver' && right.decision.text === 'Cancelled A-17';
  assert.equal(success, VARIANT === undefined, 'a success message must go out for a confirmed cancellation only');
  assert.deepEqual(right.effects, VARIANT === 'rejected-tool' ? [] : ['A-17']);
  // The raw answer is kept for diagnosis, apart from the text the host shows.
  if (VARIANT === undefined) assert.equal(right.decision.candidate, 'Done!');
} finally {
  await client.close();
  await daemon.close();
}
