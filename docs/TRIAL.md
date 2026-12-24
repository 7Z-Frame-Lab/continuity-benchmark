# Trial record

On 24 December 2026, one fresh Codex assistant session received the exported task for *The Last Claim* with no parent conversation. The session was instructed to read only the [input](../data/prompts.json) and produce one JSON file without running the evaluator. It was given no reference patch, performance target or previous response.

- **Input** — six independent notes in a single request.
- **Execution** — one response, no correction pass and no manual patch edits. The runner was invoked after the response was saved.
- **Raw output** — [trial-answer.json](../results/trial-answer.json).
- **Evaluation** — [trial-report.json](../results/trial-report.json), under `runs.candidate`. The exact backend snapshot and sampling settings were not recorded. Scoring the recorded answer is reproducible. A new generation may differ.
- **Outcome** — all 34 required changes, zero missed, wrong or unwanted changes. All six cases pass.

The lamp goes out and the key changes hands. Each shot already lists the lamp state, the key holder and the hand in use. An editor can answer these two notes by reading those labels one shot at a time. To test memory across cuts, a future trial would need to withhold some of those cues.

This example is deliberately small. It tests state labels and contains no images. It establishes that the protocol runs and exposes the cost of changing an entire scene indiscriminately. It provides no evidence about image consistency, large productions, relative model capability or GPT-Ada performance. The illustrations on the companion site are concept art and were never shown to the trial assistant.
