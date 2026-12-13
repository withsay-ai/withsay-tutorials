# Intermediate completion test

For someone who can use one SDK and inspect tool output.

## The path

1. Declare a tool, and compare success with failure:
   [Stop the wrong cancellation](../lessons/actions.protected.wrong-target/README.md), or in TypeScript,
   [Match the Python decision](../lessons/actions.protected.wrong-target-typescript/README.md).
2. Attach a framework: pick yours in [Connect my framework](../README.md#connect-my-framework).
3. Follow a correction into memory: [Correct a stored statement](../lessons/memory.mem0.correct-statement/README.md)
4. Test one withdrawal: [Read a revocation result](../lessons/withdrawal.revocation-result/README.md)

## The test

In a run that you can repeat on your machine, show three things:

1. the actual response the customer reads;
2. what happens when the call names a changed target;
3. the protected control: what did run, and on which record.

```sh
python3 scripts/run_lesson.py actions.protected.wrong-target
python3 scripts/run_lesson.py actions.protected.wrong-target --variant no-report
```

Say where your own framework can still stop a call, and where it can only change the message.

<details><summary>A complete answer names</summary>

- **Response:** the text the host renders from the decision, not the model's own sentence.
- **Changed target:** with A-170 the effect list is empty, because the tool did not run.
- **Control:** A-17 ran once. In `no-report` it also ran, yet the decision is `hold`: an effect can exist while no
  success message may be sent.
- **Limit:** the effect list is in memory. It shows nothing about a real provider or a real user interface.

</details>
