## Framework adapters

Review question: for every adapter, identify the exact point where a tool can still be stopped, the point where only
the message can change, and where no observation exists.

| Lessons | A tool can still be stopped | Only the message can change | Not observed |
| --- | --- | --- | --- |
| [OpenAI Agents, Python][i04] and [TypeScript][i05] | before dispatch, by the target check | `decision.text` | handoffs, MCP servers, streaming, the provider |
| Claude Agent SDK [hooks][i06] and [correction][i07] | `PreToolUse`, by your own check | `Stop` | a hook you did not register, text with no claim |
| [LangChain, Python][i08] and [TypeScript][i09] | only a write that repeats struck text | after the model's final answer | history it never saw, streamed text |
| [Google ADK][i10] | only a write that repeats struck text | before the answer becomes an event | what an `AgentTool` sub-agent read, streamed text |

Only the OpenAI Agents adapter in these lessons has protected delivery. On the others, authorize the action in your own
code and do not show an answer before you have read the check's result.

[i04]: ../../lessons/actions.protected.wrong-target/README.md
[i05]: ../../lessons/actions.protected.wrong-target-typescript/README.md
[i06]: ../../lessons/adapters.claude-agent-sdk.hooks/README.md
[i07]: ../../lessons/adapters.claude-agent-sdk.correction/README.md
[i08]: ../../lessons/adapters.langchain.middleware/README.md
[i09]: ../../lessons/adapters.langchain.parity/README.md
[i10]: ../../lessons/adapters.google-adk.plugin/README.md
