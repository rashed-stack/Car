#!/usr/bin/env python3
"""Convert the result files of the "before" half of r10 (written by the driver of the tree before round 6, commit
2d26c80) to round 6's form, changing nothing else.

The old driver wrote model identifiers ("model", "judge_model") and absolute scratch folders ("bundle",
"judged_from") into each result file. Round 6's driver writes role names ("model_role", "judge_model_role") and
folders relative to the repository. This script maps exactly those four fields:

  model        -> model_role        through run.py's own reader result_roles() (the brain's routing file)
  judge_model  -> judge_model_role  the same reader
  bundle       -> the bundle's path relative to the root of the tree that was run (the old tree is a git archive
                  of the repository at 2d26c80, so its persona folder is "robot/persona")
  judged_from  -> run.py's own repo_relative() (a scratch folder reads "outside the repository: <name>")

Each new field takes the old field's place in the key order; every other key and value is copied as it is, and the
script proves it (the file minus those fields equals the source minus those fields). summary.json, summary.md and
spend.json carry none of these fields and are copied byte for byte.

usage (from this folder): python3 convert_before.py SOURCE_TRIAL_DIR OLD_TREE_ROOT DEST_TRIAL_DIR
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALS = HERE.parents[2]                      # persona/evals
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(EVALS.parent))
sys.path.insert(0, str(EVALS.parents[1] / "brain"))
import run  # noqa: E402  (persona/evals/run.py of this tree: result_roles, repo_relative)

FIELDS = ("model", "judge_model", "bundle", "judged_from")


def convert(old: dict, tree_root: Path) -> dict:
    roles = run.result_roles(old)
    new = {}
    for k, v in old.items():
        if k == "model":
            new["model_role"] = roles["model_role"]
        elif k == "judge_model":
            new["judge_model_role"] = roles["judge_model_role"]
        elif k == "bundle" and isinstance(v, str) and Path(v).is_absolute():
            new["bundle"] = Path(v).resolve().relative_to(tree_root.resolve()).as_posix()
        elif k == "judged_from" and isinstance(v, str) and Path(v).is_absolute():
            new["judged_from"] = run.repo_relative(v)
        else:
            new[k] = v
    rest_old = {k: v for k, v in old.items() if k not in FIELDS}
    rest_new = {k: v for k, v in new.items() if k not in FIELDS + ("model_role", "judge_model_role")}
    assert rest_old == rest_new, old.get("id")
    assert "unrecorded" not in (new.get("model_role"), new.get("judge_model_role")), old.get("id")
    return new


def main() -> int:
    src, tree_root, dst = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(src.iterdir()):
        if f.name in ("summary.json", "summary.md", "spend.json"):
            shutil.copyfile(f, dst / f.name)
            continue
        if f.suffix != ".json":
            continue
        old = json.loads(f.read_text(encoding="utf-8"))
        new = convert(old, tree_root)
        (dst / f.name).write_text(json.dumps(new, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        n += 1
    print(f"converted {n} result files from {src.name} into {dst.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
