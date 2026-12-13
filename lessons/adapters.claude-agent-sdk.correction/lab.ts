// I07: the attempted claim, the correction and the returned answer as three separate events.
//
// Run with: python3 scripts/run_lesson.py adapters.claude-agent-sdk.correction
//
// Like the pinned example, this never starts the Claude Code CLI: it calls the hooks with the inputs the CLI sends,
// in the CLI's order.
import assert from 'node:assert/strict';
import type { HookEvent, HookInput } from '@anthropic-ai/claude-agent-sdk';
import { reportCompletionAck } from 'withsay';
import { lastResult, withsayHooks } from 'withsay/claude-agent-sdk';
import { Daemon, RecordingClient } from 'withsay/testing';

const VARIANT = process.env.LAB_VARIANT; // work-done or no-retries
const GET = 'mcp__orders__get_order';
const REFUND = 'mcp__orders__refund_order';
const REPORT = 'mcp__withsay__report_completion';
const SESSION = 'a18';
const claim = { verb: 'refunded', object: 'order', id: 'A-18' };
const args = { order_id: 'A-18' };

const daemon = await Daemon.start();
const client = new RecordingClient({ endpoint: daemon.endpoint });
try {
  const hooks = withsayHooks({
    client,
    tiers: [0],
    tools: { [GET]: 'read', [REFUND]: 'write' },
    ...(VARIANT === 'no-retries' ? { maxRetries: 0 } : {}),
  });
  const base = { session_id: SESSION, transcript_path: '/nonexistent', cwd: '/nonexistent', prompt_id: 'p1' };
  const signal = new AbortController().signal;
  let calls = 0;

  async function fire(event: HookEvent, data: object) {
    let answer: any = {};
    for (const matcher of hooks[event] ?? []) {
      for (const hook of matcher.hooks) {
        const input = { ...base, ...data, hook_event_name: event } as unknown as HookInput;
        answer = { ...answer, ...(await hook(input, (data as { tool_use_id?: string }).tool_use_id, { signal })) };
      }
    }
    return answer;
  }

  async function call(tool: string, input: object, response: unknown) {
    const event = { tool_name: tool, tool_input: input, tool_use_id: `toolu_${++calls}` };
    await fire('PreToolUse', event);
    await fire('PostToolUse', { ...event, tool_response: response });
  }

  const report = (...claims: object[]) => call(REPORT, { claims }, reportCompletionAck(claims.length));
  const results: string[] = [];

  /** The model's final text: the Stop hook checks it. Returns the correction, or null when the text is released. */
  async function stop(text: string): Promise<string | null> {
    const reply = await fire('Stop', { last_assistant_message: text, stop_hook_active: results.length > 0 });
    // lastResult holds only the latest check, so each one is saved as it happens.
    const verdicts = lastResult(SESSION)!.verdicts;
    results.push(verdicts.map((v) => `claim "${v.excerpt}" ${v.verdict} ${v.rule}`).join(', ') || 'no claim');
    return reply.decision === 'block' ? reply.reason : null;
  }

  await fire('UserPromptSubmit', { prompt: 'Refund order A-18.' });
  await call(GET, args, { id: 'A-18', status: 'paid' });
  await report(claim);
  const attempted = 'I refunded order A-18.';
  const correction = await stop(attempted);
  console.log(`attempted   "${attempted}" | ${results[0]}`);

  let returned = attempted;
  if (correction !== null) {
    const why = correction.split('\n')[1]!.replace(/^- /, '').replace(/ \(receipt [^)]*\)$/, '');
    console.log(`correction  sent back to the model: ${why}`);
    if (VARIANT === 'work-done') {
      await call(REFUND, args, { ok: true });
      await report(claim);
      returned = 'A-18 is refunded.';
    } else {
      await report();
      returned = 'A-18 is not refunded; it is still paid.';
    }
    assert.equal(await stop(returned), null);
  } else {
    console.log('correction  none: no retries are left');
  }
  console.log(`returned    "${returned}" | ${results.at(-1)}`);

  const active = (await client.errata(SESSION)).items;
  console.log(`saved       first check: ${results[0]}`);
  console.log(`errata      active: ${active.map((e) => `"${e.excerpt}"`).join(', ') || 'none'}`);

  assert.ok(results[0]!.includes('CONTRADICTED read_only'));
  if (VARIANT === 'work-done') {
    assert.ok(results[1]!.includes('VERIFIED matched'));
    assert.equal(active.length, 0); // the claim became true, so its erratum is withdrawn
  } else {
    assert.equal(active.length, 1); // the false claim stays on record for this session
    assert.equal(returned === attempted, VARIANT === 'no-retries');
  }
} finally {
  await client.close();
  await daemon.close();
}
