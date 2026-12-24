# One failure worth keeping

The `all_shots` control changes the umbrella in all twelve shots. A check that counts only correct edits gives it eight out of eight. Looking at the other shots reveals the error.

| Case | Shots | Expected | Control output | Result |
| --- | --- | --- | --- | --- |
| Umbrella | S01–S03, S05–S07, S09, S12 | Cobalt blue | Cobalt blue | 8 correct edits |
| Umbrella | S04, S08, S10, S11 | Leave unchanged | Cobalt blue | 4 unintended edits |

This is a deterministic failure example. The control uses the reference assignment. It does not call a model. See the `umbrella` case in the [saved control scores](../results/baselines.json) and the [scoring rules](EVALUATION.md).

## Recording a new failure

1. Reproduce the smallest example using invented shot descriptions or material cleared for sharing.
2. Record the tested system and version, request, initial shot state, approved exceptions and edits returned.
3. Compare the expected and actual states by shot. Separate missed edits, wrong values and changes outside the request.
4. Record the elapsed correction time, intervention count and whether the same failure recurs after a second note.
5. If reviewers inspect rendered images, keep that finding separate from the score for structured data.

Remove private footage, identifying details, personal correspondence and credentials before sharing a report. The public example contains only the fictional scene.
