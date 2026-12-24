# Scoring edits in *The Last Claim*

The director asks for a new umbrella color. In the close-up of Mei at the grille, the umbrella has left the frame. A correct revision changes the earlier wide shot, preserves the close-up, and remembers the new color when the umbrella returns.

This small test covers **12 shots, 6 independent revisions and 34 required changes** to structured storyboard data. It measures how precisely an editor revises shot metadata. Image quality, rendered continuity and acting remain outside its scope.

## Run the controls

Use Python 3.9 or newer from the project root. The scorer runs offline with the standard library.

```sh
python tools/test_evaluate.py
python tools/evaluate.py
python tools/evaluate.py --output controls.json --export-prompts prompts.json
```

The second command prints the report. The third saves it and creates a separate task file. The default input is `data/story.json`. Use `--data path/to/story.json` to select another fixture.

| Control | Rule | Correct | Missed | Wrong | Unwanted | Exact cases |
|---|---|---:|---:|---:|---:|---:|
| `no_change` | Keep every field as written | 0 | 34 | 0 | 0 | 0/6 |
| `first_only` | Apply the first reference edit in each case | 6 | 28 | 0 | 0 | 0/6 |
| `all_shots` | Apply that first field and value to every shot | 34 | 0 | 0 | 38 | 0/6 |
| `reference` | Replay all reference edits | 34 | 0 | 0 | 0 | 6/6 |

These deterministic controls check the scorer. The last three have access to the answer key. The controls do not invoke a model. A separate Codex response is documented in [TRIAL.md](TRIAL.md). The blanket edit explains why counting correct changes alone can be misleading.

## Score a new attempt

Give the editor or model only `prompts.json`. It contains the original shots, six instructions and an output format. Keep the answer key in `data/story.json` out of the session. A public fixture is suitable for demonstrations and regression checks. For a blind comparison, use fresh unpublished scenes and record the model version, settings, retries and any manual corrections.

Save the response as UTF-8 JSON. This deliberately incomplete attempt changes just one shot and abstains on the five remaining cases.

```json
{
  "cases": [
    {"id": "umbrella", "patch": [{"shot": "S01", "field": "umbrellaColor", "value": "Cobalt blue"}]},
    {"id": "hand", "patch": []},
    {"id": "number", "patch": []},
    {"id": "lamp", "patch": []},
    {"id": "scarf", "patch": []},
    {"id": "lining", "patch": []}
  ]
}
```

```sh
python tools/evaluate.py --candidate candidate.json --output report.json
```

Read `runs.candidate.summary` for totals and `runs.candidate.cases` for individual outcomes. The sample scores 1 correct change, 33 misses and 0 exact cases.

## Scoring rules

Every instruction starts from the original scene. Each editable cell is a shot ID paired with a field in that shot’s `state`. Values are case-sensitive strings, including numeric labels such as `"681"`. Omitted cells and assignments equal to the original value leave the scene unchanged.

- **Correct** counts required cells set to the requested value.
- **Missed** counts required cells still at their original value.
- **Wrong** counts required cells changed to another value.
- **Unwanted** counts changes to cells outside the requested revision.

For each case, `expected = correct + missed + wrong`. A case is perfect when missed, wrong and unwanted counts are all zero. The exact-case rate is the fraction of perfect cases, from 0 to 1. Every case has equal weight in that rate.

Include each case ID exactly once. A patch can be empty. Assign a shot and field pair at most once per case. Unknown IDs, unknown fields, duplicate assignments, malformed records and missing cases stop scoring with an error. Array order has no effect on candidate scores.
