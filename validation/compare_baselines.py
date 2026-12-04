"""Lock and check model outputs against validation/_baselines.

Used by cli.py validate; also runnable directly:

    python validation/compare_baselines.py check [--rtol 1e-6]

Baselines are stored flat as <mechanism>__<filename> (nested folders use `--`).
`check` deep-compares every current models/*/outputs file against its locked copy:
floats within rtol, everything else exact, run-date keys ignored. Exit 1 on any
difference. Importable: compare_json(), compare_table(), check_files(), write_digest().
"""
import argparse
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BASELINES = REPO / "validation" / "_baselines"
IGNORE_KEYS = {"date", "generated", "generated_at", "timestamp", "run_date", "built", "notebook"}


def _diff_json(a, b, path, rtol, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in IGNORE_KEYS:
                continue
            if k not in a or k not in b:
                out.append(f"{path}.{k}: {'missing in current' if k not in b else 'new in current'}")
                continue
            _diff_json(a[k], b[k], f"{path}.{k}", rtol, out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: length {len(a)} -> {len(b)}")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            _diff_json(x, y, f"{path}[{i}]", rtol, out)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
            return
        if not math.isclose(a, b, rel_tol=rtol, abs_tol=1e-12):
            out.append(f"{path}: {a} -> {b}")
    elif a != b:
        out.append(f"{path}: {a!r} -> {b!r}")


def compare_json(baseline_path, current_path, rtol=1e-6):
    out = []
    _diff_json(json.loads(Path(baseline_path).read_text()), json.loads(Path(current_path).read_text()), "$", rtol, out)
    return out


def _read_table(p):
    import pandas as pd
    p = Path(p)
    return pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)


def compare_table(baseline_path, current_path, rtol=1e-6):
    import pandas as pd
    a, b = _read_table(baseline_path), _read_table(current_path)
    out = []
    if set(a.columns) != set(b.columns):
        out.append(f"columns differ: {sorted(set(a.columns) ^ set(b.columns))}")
        return out
    if len(a) != len(b):
        out.append(f"rows {len(a)} -> {len(b)}")
        return out
    cols = list(a.columns)
    a = a[cols].sort_values(cols).reset_index(drop=True)
    b = b[cols].sort_values(cols).reset_index(drop=True)
    for c in cols:
        if pd.api.types.is_numeric_dtype(a[c]) and pd.api.types.is_numeric_dtype(b[c]):
            x, y = a[c].astype(float).to_numpy(), b[c].astype(float).to_numpy()
            bad = ~((abs(x - y) <= rtol * abs(x) + 1e-12) | (pd.isna(x) & pd.isna(y)))
            if bad.any():
                i = int(bad.argmax())
                out.append(f"column {c}: {int(bad.sum())} cells differ (first: row {i} {x[i]} -> {y[i]})")
        elif not a[c].astype(str).equals(b[c].astype(str)):
            out.append(f"column {c}: non-numeric values differ")
    return out


def check_files(mapping, rtol=1e-6):
    """mapping: {baseline_filename: current_path}. Returns {filename: [diffs]} for files with diffs."""
    problems = {}
    for name, cur in mapping.items():
        base = BASELINES / name
        if not base.exists():
            problems[name] = ["no baseline locked (run `python cli.py validate --lock` after logging the change)"]
            continue
        if not Path(cur).exists():
            problems[name] = [f"current file missing: {cur}"]
            continue
        diffs = compare_json(base, cur, rtol) if name.endswith(".json") else compare_table(base, cur, rtol)
        if diffs:
            problems[name] = diffs
    return problems


def write_digest(headline_results_json):
    """Human-readable digest of the numbers that must never drift silently."""
    d = json.loads(Path(headline_results_json).read_text())
    digest = {
        "locked_from_build": d.get("generated"),
        "mechanism": d.get("mechanism"),
        "headline": d.get("headline"),
        "scenarios": {k: v.get("value") for k, v in (d.get("scenarios") or {}).items()},
    }
    BASELINES.mkdir(parents=True, exist_ok=True)
    (BASELINES / "headline.json").write_text(json.dumps(digest, indent=1) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["check"])
    ap.add_argument("--rtol", type=float, default=1e-6)
    args = ap.parse_args()
    sys.path.insert(0, str(REPO))
    import cli  # noqa: E402  (the repo's cli.py knows how outputs map to baseline names)
    problems = check_files(cli._current_outputs(), args.rtol)
    for name, diffs in problems.items():
        print(f"DIFF {name}")
        for d in diffs[:15]:
            print(f"   {d}")
    total = len(cli._current_outputs())
    print(f"{total - len(problems)}/{total} files match baselines")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
