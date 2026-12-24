"""Offline scoring for structured continuity edits. Requires Python 3.9 or newer."""

import argparse
import json
import sys
from pathlib import Path


DEFAULT_DATA = Path(__file__).resolve().parents[1] / "data" / "story.json"
COUNTS = ("expected", "correct", "missed", "wrong", "unwanted")
SHOT_KEYS = ("id", "time", "framing", "action", "dialogue", "state")
CASE_KEYS = ("id", "title", "instruction")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def label(value):
    return isinstance(value, str) and bool(value.strip())


def indexed(rows, name):
    require(isinstance(rows, list) and rows, f"{name} must be a nonempty array")
    by_id = {}
    for i, row in enumerate(rows):
        require(isinstance(row, dict), f"{name}[{i}] must be an object")
        key = row.get("id")
        require(label(key), f"{name}[{i}] needs a string id")
        require(key not in by_id, f"{name} contains duplicate id {key!r}")
        by_id[key] = row
    return by_id


def parse_patch(patch, states, name, reference=False):
    """Return a sparse map of actual changes, keyed by (shot id, field)."""
    require(isinstance(patch, list), f"{name} must be an array")
    if reference:
        require(patch, f"{name} must specify at least one change")
    changes = {}
    for i, change in enumerate(patch):
        loc = f"{name}[{i}]"
        keys = {"shot", "field", "value"}
        require(isinstance(change, dict) and set(change) == keys,
                f"{loc} needs exactly shot, field and value")
        require(all(label(change[k]) for k in keys), f"{loc} needs nonempty strings")
        shot, field, value = change["shot"], change["field"], change["value"]
        require(shot in states, f"{loc} has unknown shot {shot!r}")
        require(field in states[shot], f"{loc} has unknown field {field!r}")
        require((shot, field) not in changes, f"{loc} repeats {shot}.{field}")
        if reference:
            require(value != states[shot][field], f"{loc} leaves {shot}.{field} unchanged")
        changes[shot, field] = value
    return {k: v for k, v in changes.items() if v != states[k[0]][k[1]]}


def validate_story(story):
    require(isinstance(story, dict), "story must be an object")
    require(label(story.get("title")) and label(story.get("logline")),
            "story needs a title and a logline")
    shots = indexed(story.get("shots"), "shots")
    states = {}
    fields = None
    for shot_id, shot in shots.items():
        for field in ("time", "framing", "action"):
            require(label(shot.get(field)), f"{shot_id} needs a string {field}")
        require(isinstance(shot.get("dialogue"), str), f"{shot_id} needs string dialogue")
        state = shot.get("state")
        require(isinstance(state, dict) and state, f"{shot_id} needs a nonempty state")
        require(all(label(k) and label(v) for k, v in state.items()),
                f"{shot_id} needs nonempty string fields and values")
        if fields is None:
            fields = set(state)
        require(set(state) == fields, f"{shot_id} has inconsistent state fields")
        states[shot_id] = state

    cases = indexed(story.get("cases"), "cases")
    reference = {}
    for case_id, case in cases.items():
        require(label(case.get("title")) and label(case.get("instruction")),
                f"{case_id} needs a title and an instruction")
        reference[case_id] = parse_patch(case.get("patch"), states,
                                         f"reference {case_id}.patch", reference=True)
    return states, reference


def parse_candidate(candidate, states, reference):
    require(isinstance(candidate, dict) and set(candidate) == {"cases"},
            "candidate needs exactly one top-level 'cases' field")
    rows = indexed(candidate["cases"], "candidate.cases")
    require(set(rows) == set(reference),
            f"case ids differ: missing {sorted(reference.keys() - rows.keys())}, "
            f"unexpected {sorted(rows.keys() - reference.keys())}")
    patches = {}
    for case_id, row in rows.items():
        require(set(row) == {"id", "patch"}, f"candidate {case_id} needs exactly id and patch")
        patches[case_id] = parse_patch(row["patch"], states, f"candidate {case_id}.patch")
    return patches


def score(reference, predictions):
    rows = []
    for case_id, target in reference.items():
        actual = predictions[case_id]
        common = actual.keys() & target.keys()
        correct = sum(actual[k] == target[k] for k in common)
        rows.append({
            "id": case_id,
            "expected": len(target),
            "correct": correct,
            "missed": len(target) - len(common),
            "wrong": len(common) - correct,
            "unwanted": len(actual) - len(common),
            "perfect": actual == target,
        })
    summary = {key: sum(row[key] for row in rows) for key in COUNTS}
    summary["perfectCases"] = sum(row["perfect"] for row in rows)
    summary["exactCaseRate"] = summary["perfectCases"] / len(rows)
    return {"summary": summary, "cases": rows}


def evaluate(story, candidate=None):
    states, reference = validate_story(story)
    first, broadcast = {}, {}
    for case_id, patch in reference.items():
        key, value = next(iter(patch.items()))
        field = key[1]
        first[case_id] = {key: value}
        broadcast[case_id] = {(sid, field): value for sid, state in states.items()
                              if state[field] != value}
    runs = {
        "no_change": score(reference, {case_id: {} for case_id in reference}),
        "first_only": score(reference, first),
        "all_shots": score(reference, broadcast),
        "reference": score(reference, reference),
    }
    if candidate is not None:
        runs["candidate"] = score(reference, parse_candidate(candidate, states, reference))
    return {"title": story["title"], "shotCount": len(states),
            "caseCount": len(reference), "runs": runs}


def prompts(story):
    """Only expose scene metadata and instructions from an explicit allowlist."""
    return {
        "task": (
            "Apply each instruction independently to the original shots. Change only state "
            "fields. Use the exact value labels from the instruction. Leave all other fields "
            "unchanged. Return a single JSON object following responseFormat. Include every "
            "case id exactly once. For each patch, list each changed shot and field once. "
            "For no changes, supply an empty array."
        ),
        "responseFormat": {"cases": [{"id": "<case id>", "patch": [
            {"shot": "<shot id>", "field": "<state field>", "value": "<new label>"}
        ]}]},
        "title": story["title"],
        "logline": story["logline"],
        "shots": [{k: shot[k] for k in SHOT_KEYS} for shot in story["shots"]],
        "cases": [{k: case[k] for k in CASE_KEYS} for case in story["cases"]],
    }


def as_json(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def check_paths(inputs, outputs):
    seen = [p for p in inputs if p is not None]
    for out in outputs:
        if out is None:
            continue
        for path in seen:
            same = out.resolve() == path.resolve()
            if not same and out.exists() and path.exists():
                same = out.samefile(path)
            require(not same, f"choose a separate output path for {out}")
        seen.append(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="story JSON")
    parser.add_argument("--candidate", type=Path, help="score one set of proposed edits")
    parser.add_argument("--output", type=Path, help="write the report here instead of stdout")
    parser.add_argument("--export-prompts", type=Path, help="write tasks without reference edits")
    args = parser.parse_args(argv)
    try:
        check_paths([args.data, args.candidate], [args.output, args.export_prompts])
        story = read_json(args.data)
        candidate = None
        if args.candidate is not None:
            candidate = read_json(args.candidate)
            require(isinstance(candidate, dict), "candidate must be a JSON object")
        report = evaluate(story, candidate)
        if args.export_prompts:
            args.export_prompts.write_text(as_json(prompts(story)), encoding="utf-8")
        if args.output:
            args.output.write_text(as_json(report), encoding="utf-8")
        else:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8")
            sys.stdout.write(as_json(report))
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
