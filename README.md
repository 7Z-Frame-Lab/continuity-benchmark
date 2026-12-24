# The Last Claim

**A storyboard continuity benchmark from [7Z Frame Lab](https://lab.mevius7z.com/)**

12 shots · 6 independent revisions · 34 required changes · Python 3.9+

[Try the interactive edit](https://lab.mevius7z.com/#study) · [Read the screenplay](docs/SCENE.md) · [Review the scoring rules](docs/EVALUATION.md)

In a railway lost property office, a folded red umbrella holds the key to a locked case. The director wants it blue. It disappears during a close-up and returns for the last shot. **Which shots should change?**

| Original prop | Requested color |
|:---:|:---:|
| [![Red umbrella at the counter](docs/images/red.png)](https://lab.mevius7z.com/#study) | [![Blue umbrella at the counter](docs/images/blue.png)](https://lab.mevius7z.com/#study) |

These are concept illustrations. The test uses the written shot states below.

| Shot | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Change umbrella color | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | – | ✓ | – | – | ✓ |

An editor needs to change eight visible appearances and leave four offscreen shots alone. The scorer compares edits at the level of individual storyboard fields, so an unnecessary change counts even when every required edit is correct.

## Reproduce the results

Run from the repository root. The checks run offline with the Python standard library.

```sh
python -B tools/verify.py
```

This runs the unit tests, exports the task without its answer key, regenerates the control scores and scores the [saved response](results/trial-answer.json). It checks all three generated files against the published copies. The [CI workflow](.github/workflows/verify.yml) uses the same command.

## What the scorer found

Every note starts from the original one-minute scene. Each shot tracks eight fields. The six tasks cover prop visibility, a key changing hands, a repeated claim number, a lighting outage, a scarf and the lining of the case.

| Approach | Correct changes | Missed | Wrong | Unwanted | Exact cases |
|---|---:|---:|---:|---:|---:|
| Leave unchanged | 0 | 34 | 0 | 0 | 0/6 |
| First requested change only | 6 | 28 | 0 | 0 | 0/6 |
| Same assignment in all shots | 34 | 0 | 0 | 38 | 0/6 |
| Codex, one attempt | 34 | 0 | 0 | 0 | 6/6 |

The first three rows are [deterministic controls](results/baselines.json). The last row comes from one Codex response to the exported text task. Replaying that response reproduces the [report](results/trial-report.json). A new response may differ. Read the [trial record](docs/TRIAL.md) for conditions and limits. The [failure example](docs/FAILURES.md) shows how to report one mistake without sharing production assets.

## Try a fresh response

1. Give only [prompts.json](data/prompts.json) to the editor or model. It contains the original shot data, instructions and response schema. Keep the [answer key](data/story.json), demo, README and examples out of the trial.
2. Store its JSON reply as `candidate.json` without a Markdown code fence.
3. Run `python tools/evaluate.py --candidate candidate.json --output candidate-report.json`.
4. Inspect `runs.candidate.cases` in the report for misses and unintended edits.

The [scorer](tools/evaluate.py) accepts a list of edits per note. For instance, the following single edit changes only the first shot.

```json
{"shot": "S01", "field": "umbrellaColor", "value": "Cobalt blue"}
```

See the [complete example](docs/EVALUATION.md#score-a-new-attempt) for the required envelope and all six case IDs.

## Scope

The evaluator checks structured text. It cannot detect visual errors in rendered frames. A single public scene is useful for demonstrations and regression tests. A model comparison would require fresh, undisclosed scenes and a documented sampling protocol. The [roadmap](docs/ROADMAP.md) describes proposed follow-up experiments.
