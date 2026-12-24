# Proposed experiments

The current release covers six independent notes on one scene. These follow-up experiments are proposals. No results have been collected for them.

| Question | Proposed test | What to measure |
|---|---|---|
| Can an editor remember an object across scenes? | Give two similar umbrellas different owners. Reintroduce them after a time jump, with one shown only in a reflection. | Missed appearances, changes to the wrong object and changes made while an object is offscreen. |
| Can an editor respect a later exception? | Apply a global change, approve a subset of shots, then request one local exception. Preserve the earlier changes elsewhere. | Errors after each revision, regressions in approved shots and the fraction of sequences that finish exactly correct. |
| Does the rendered image follow the plan? | Render the original and revised plans under the same settings. Have reviewers independently label visible changes in randomized order. | Disagreements between the plan and the image, reviewer agreement and manual correction time. |

## Before comparing systems

1. Reserve new scenes for evaluation. Keep the reference changes separate from the prompts.
2. Define the correct result after each step, including explicit exceptions. Record which shots were approved.
3. Record model version, settings, retry budget, elapsed time and any human intervention.
4. Publish per-scene counts and failure examples alongside totals. Report text accuracy and visual agreement separately.

The [scoring rules](EVALUATION.md) and [trial record](TRIAL.md) document the measurements available today.
