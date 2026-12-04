#!/usr/bin/env python3
"""CBP energy DSGE: single entry point.

    python cli.py status                       headline from models/levy-reform + what is stale
    python cli.py fetch                        run data/fetch_*.py (or list the raw-data manifests)
    python cli.py build                        run data/build_*.py (raw -> processed)
    python cli.py run [--only M] [--from M]    execute STEPS in order (scripts via python)
    python cli.py run --with-optional          ... and the CBP sensitivity runs (about an hour)
    python cli.py validate [--lock] [--rtol R] baselines, results.json headers, sense checks, validation/check_*.py
    python cli.py all                          build -> run -> validate

Run order is the STEPS table below, never the filenames. calibration rebuilds the data-based parameters
of the 2025 base calibration (models/levy-reform/base_2025.mod) and checks them. levy-reform calibrates the
model's household deciles, firm groups, cheaper-finance path, 2030s electricity mix, 2035 energy demand,
clean supply, retail prices and fuel switching from data/raw and the base calibration; fits energy-intensive
firms to 2022; builds the flexible-price economy for potential output; and runs the four interventions
(uk_energy_dsge.mod), then the optional sensitivity, funding, package and range runs. There are no loops.
"""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent
MODELS = REPO / "models"
DATA = REPO / "data"
DASH = REPO / "dashboard"
VALIDATION = REPO / "validation"
sys.path.insert(0, str(REPO))
from models._lib.results import validate_results  # noqa: E402
from validation.compare_baselines import BASELINES, check_files, write_digest  # noqa: E402

# ---------------------------------------------------------------- run order
# (folder under models/, file to execute). A folder may appear more than once.
STEPS = [
    ("calibration", "calibrate.py"),  # the 2025 base calibration's data-based parameters
    ("levy-reform", "calibrate_mix.py"),  # the 2030s electricity mix, before households are matched to spending
    ("levy-reform", "calibrate_demand.py"),  # 2035 energy demand and electricity sales (NESO FES)
    ("levy-reform", "calibrate_supply.py"),  # build period, curtailment and learning parameters
    ("levy-reform", "calibrate_retail.py"),  # the price cap's wholesale shares and lag weights
    ("levy-reform", "calibrate_households.py"),  # deciles matched to 2035 spending; the levy path
    ("levy-reform", "calibrate_switching.py"),  # firms' fuel-switching speed (solves the model, 2025 economy)
    ("levy-reform", "calibrate_sectors.py"),  # the three firm groups
    ("levy-reform", "calibrate_finance.py"),  # cheaper finance's path: bill savings, lending book, capacity wedge
    ("levy-reform", "check_eii_europe.py"),  # energy-intensive output across Europe in 2022: the closures target
    ("levy-reform", "calibrate_eii_cbp.py"),  # energy-intensive firms and plant closures, fitted to the 2022 back-cast
    ("levy-reform", "calibrate_cbp_households.py"),  # higher-rate incidence and fixed network charges by decile
    ("levy-reform", "build_flex_block.py"),  # the flexible-price economy that defines potential output
    ("levy-reform", "run_cbp.py"),  # the four interventions (about 20 minutes)
    ("levy-reform", "backcast_2022.py"),  # the 2022 back-cast against the outturns
    ("levy-reform", "price_shocks.py"),  # world gas and oil price shocks, 2035 and 2025 economies
    ("levy-reform", "review/sensitivity_cbp.py"),  # each driver at its bounds (slow; optional)
    ("levy-reform", "review/higher_rate_probe.py"),  # the higher-rate route's calibrations and drivers (optional)
    ("levy-reform", "review/financing_matrix.py"),  # every intervention under every funding route (optional)
    ("levy-reform", "review/finance_risks_cbp.py"),  # cheaper finance's loan book and write-off risks (optional)
    ("levy-reform", "review/packages_cbp.py"),  # the interventions together (optional)
    ("levy-reform", "review/model_choices_cbp.py"),  # headlines under each model choice and catch-up date (optional)
    ("levy-reform", "review/ranges_cbp.py"),  # ranges and drivers from those runs (optional)
    ("levy-reform", "review/egl_bounds_cbp.py"),  # the levy route with hedging and a risk premium (optional)
    ("levy-reform", "write_cbp_tables.py"),  # the results tables in README.md and docs/, from the outputs
    ("levy-reform", "write_cbp_charts.py"),  # the README's chart of the levy reform by decile (docs/img/)
]
OPTIONAL_STEPS = {
    ("levy-reform", "review/sensitivity_cbp.py"),
    ("levy-reform", "review/ranges_cbp.py"),
    ("levy-reform", "review/higher_rate_probe.py"),
    ("levy-reform", "review/financing_matrix.py"),
    ("levy-reform", "review/finance_risks_cbp.py"),
    ("levy-reform", "review/packages_cbp.py"),
    ("levy-reform", "review/model_choices_cbp.py"),
    ("levy-reform", "review/egl_bounds_cbp.py"),
}
HEADLINE = "levy-reform"  # mechanism whose results.json carries the model headline
RETIRED = {}  # {"folder": "why it is kept but not run"}
ARCHIVED = {}
FOLDERS = list(dict.fromkeys(f for f, _ in STEPS))
RUN_MANIFEST = VALIDATION / "run_manifest.json"
LOCKED_SUFFIXES = (".json", ".parquet", ".csv")


def _run(cmd, cwd, label):
    t0 = time.time()
    print(f"  > {label}", flush=True)
    r = subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True, env={**__import__("os").environ, "PYTHONPATH": str(REPO)}
    )
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-6000:])
        sys.exit(f"FAILED: {label}")
    print(f"    done in {time.time() - t0:.0f}s", flush=True)


def outputs_dir(folder):
    return MODELS / folder / "outputs"


def results_path(folder):
    return outputs_dir(folder) / "results.json"


def code_hash(path):
    """Hash of a notebook's code cells (or a script's text): stable across execution, changes when logic changes."""
    if path.suffix == ".ipynb":
        nb = json.loads(path.read_text())
        src = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    else:
        src = path.read_text()
    return hashlib.sha1(src.encode()).hexdigest()[:12]


def _manifest():
    return json.loads(RUN_MANIFEST.read_text()) if RUN_MANIFEST.exists() else {}


def _record_run(folder, fname):
    m = _manifest()
    m[f"{folder}/{fname}"] = {
        "code_hash": code_hash(MODELS / folder / fname),
        "ran_at": time.strftime("%Y-%m-%d %H:%M"),
    }
    RUN_MANIFEST.parent.mkdir(exist_ok=True)
    RUN_MANIFEST.write_text(json.dumps(m, indent=1) + "\n")


# ---------------------------------------------------------------- status
def cmd_status(args):
    rp = results_path(HEADLINE)
    if not rp.exists():
        sys.exit(f"no results for headline mechanism {HEADLINE!r} yet: run `python cli.py run`")
    d = json.loads(rp.read_text())
    h, sc = d["headline"], d["scenarios"]
    print(f"{d.get('label', HEADLINE)}: {h['value']} {h['units']}" + (f" ({h['label']})" if h.get("label") else ""))
    print("  scenarios: " + "  ".join(f"{k} {v['value']}" for k, v in sc.items()))
    print(f"  status: {d.get('status')}   generated: {d.get('generated')}")
    stale, manifest = [], _manifest()
    for folder, fname in STEPS:
        key = f"{folder}/{fname}"
        if not results_path(folder).exists():
            stale.append(f"{folder}: no results.json")
        elif key not in manifest:
            stale.append(f"{key}: never run through cli.py")
        elif manifest[key]["code_hash"] != code_hash(MODELS / folder / fname):
            stale.append(f"{key}: code changed since last run ({manifest[key]['ran_at']})")
    mj = DASH / "public/model.json"
    if mj.exists() and rp.stat().st_mtime > mj.stat().st_mtime + 1:
        stale.append("dashboard model.json older than results (run `python cli.py dashboard`)")
    elif not mj.exists() and (DASH / "build.py").exists():
        stale.append("dashboard never built (run `python cli.py dashboard`)")
    print("  stale: " + ("; ".join(stale) if stale else "nothing"))


# ---------------------------------------------------------------- fetch / build
def cmd_fetch(args):
    scripts = sorted(DATA.glob("fetch_*.py"))
    for s in scripts:
        _run([sys.executable, str(s)], REPO, f"fetch {s.name}")
    mans = sorted((DATA / "raw").glob("*/manifest.md"))
    if not scripts:
        print(
            "no data/fetch_*.py scripts; raw inputs are retrieved by hand; manifests:"
            if mans
            else "no raw-data manifests found"
        )
    for m in mans:
        print(f"{m.parent.name}/")
        for line in m.read_text().splitlines():
            if re.match(r"\s*[-*]?\s*\*\*(Source|Retrieved|Retrieval|License|Licence|Consumed by|URL)", line, re.I):
                print("   " + line.strip())


def cmd_build(args):
    scripts = sorted(DATA.glob("build_*.py"))
    if not scripts:
        print("no data/build_*.py scripts")
    for s in scripts:
        _run([sys.executable, str(s)], REPO, f"build {s.name}")


# ---------------------------------------------------------------- run
def _check_results(folder):
    rp = results_path(folder)
    if not rp.exists():
        print(f"    ! {folder}: no outputs/results.json written")
        return
    try:
        for w in validate_results(json.loads(rp.read_text())):
            print(f"    ! {folder}: {w}")
    except ValueError as e:
        print(f"    ! {folder}: {e}")


def cmd_run(args):
    steps = list(STEPS)
    if args.only:
        steps = [s for s in steps if s[0] == args.only]
    if getattr(args, "from_", None):
        idx = next((i for i, s in enumerate(steps) if s[0] == args.from_), None)
        if idx is None:
            sys.exit(f"unknown mechanism: {args.from_}")
        steps = steps[idx:]
    if not getattr(args, "with_optional", False):
        steps = [s for s in steps if s not in OPTIONAL_STEPS]
    if not steps:
        sys.exit("nothing to run: add (folder, file) pairs to STEPS in cli.py")
    last = {folder: i for i, (folder, _) in enumerate(steps)}
    for i, (folder, fname) in enumerate(steps):
        cwd = MODELS / folder
        outputs_dir(folder).mkdir(exist_ok=True)
        if fname.endswith(".ipynb"):
            _run(
                [
                    sys.executable,
                    "-m",
                    "jupyter",
                    "nbconvert",
                    "--to",
                    "notebook",
                    "--execute",
                    "--inplace",
                    "--ExecutePreprocessor.timeout=1800",
                    fname,
                ],
                cwd,
                f"{folder}/{fname}",
            )
        else:
            _run([sys.executable, fname], cwd, f"{folder}/{fname}")
        if last[folder] == i:
            _check_results(folder)
        _record_run(folder, fname)
    print("run complete")


# ---------------------------------------------------------------- validate
def _baseline_name(folder, filename):
    return f"{folder.replace('/', '--')}__{filename}"


def _current_outputs():
    """{baseline_name: path} for every locked-type file under models/*/outputs, subfolders included."""
    out = {}
    for p in sorted(MODELS.glob("**/outputs/**/*")):
        if p.suffix not in LOCKED_SUFFIXES or "_lib" in p.parts or p.name.startswith(".") or not p.is_file():
            continue
        outputs = next(a for a in p.parents if a.name == "outputs")
        folder = outputs.parent.relative_to(MODELS).as_posix()
        out[_baseline_name(folder, p.relative_to(outputs).as_posix().replace("/", "--"))] = p
    return out


def _sense_checks(d):
    for e in d.get("sense_checks") or []:
        if isinstance(e, dict):
            yield e.get("check", "?"), e.get("status", "pass"), bool(e.get("critical"))


def _write_validation_report(folder, d, baseline_problems, header_problems):
    review = MODELS / folder / "review"
    review.mkdir(exist_ok=True)
    lines = [
        f"# Validation report: {folder}",
        "",
        f"Generated by `python cli.py validate` on {time.strftime('%Y-%m-%d')}. Do not edit by hand.",
        "",
        f"- Results build date: {d.get('generated')}",
        f"- Status: {d.get('status')}",
        f"- Headline: {d['headline']['value']} {d['headline']['units']}"
        if isinstance(d.get("headline"), dict)
        else "- Headline: (no header)",
        f"- Header: {'ok' if not header_problems else 'PROBLEMS, see below'}",
        f"- Baseline comparison: {'no differences' if not baseline_problems else 'DIFFERENCES, see below'}",
        "",
    ]
    checks = list(_sense_checks(d))
    if checks:
        lines += ["## Sense checks", "", "| Check | Result |", "|---|---|"]
        lines += [f"| {n} | {s + (' (critical)' if c and s == 'fail' else '')} |" for n, s, c in checks]
    if header_problems:
        lines += ["", "## Header problems", ""] + [f"- {x}" for x in header_problems]
    if baseline_problems:
        lines += ["", "## Baseline differences", ""] + [f"- {x}" for x in baseline_problems]
    (review / "validation-report.md").write_text("\n".join(lines) + "\n")


def cmd_validate(args):
    current = _current_outputs()
    if args.lock:
        BASELINES.mkdir(parents=True, exist_ok=True)
        for old in BASELINES.iterdir():
            if old.suffix in LOCKED_SUFFIXES and old.name != "headline.json":
                old.unlink()
        for name, p in current.items():
            shutil.copy2(p, BASELINES / name)
        if results_path(HEADLINE).exists():
            write_digest(results_path(HEADLINE))
        print(f"locked {len(current)} files into validation/_baselines")
        return
    ok = True
    problems = check_files(current, args.rtol)
    for name, diffs in problems.items():
        print(f"DIFF {name}")
        for d in diffs[:10]:
            print(f"   {d}")
    print(f"[baselines] {len(current) - len(problems)}/{len(current)} files match")
    ok &= not problems
    crit_fail, warn_fail = 0, 0
    for folder in FOLDERS + list(RETIRED):
        rp = results_path(folder)
        if not rp.exists():
            print(f"[results] {folder}: missing results.json")
            ok = False
            continue
        d = json.loads(rp.read_text())
        header_problems = []
        try:
            header_problems += validate_results(d)
        except ValueError as e:
            header_problems.append(str(e))
            ok = False
        for hp in header_problems:
            print(f"[results] {folder}: {hp}")
        fp = [k for k in problems if k.startswith(_baseline_name(folder, ""))]
        _write_validation_report(folder, d, [f"{k}: {'; '.join(problems[k][:3])}" for k in fp], header_problems)
        for name, status, critical in _sense_checks(d):
            if status == "fail":
                if critical:
                    crit_fail += 1
                    print(f"[sense] {folder}: CRITICAL FAIL: {name}")
                else:
                    warn_fail += 1
                    print(f"[sense] {folder}: fail (warn): {name}")
            elif status == "warn":
                warn_fail += 1
                print(f"[sense] {folder}: warn: {name}")
    print(f"[sense] {crit_fail} critical failures, {warn_fail} warnings")
    ok &= crit_fail == 0
    for script in sorted(VALIDATION.glob("check_*.py")):
        r = subprocess.run([sys.executable, str(script)], cwd=REPO, capture_output=True, text=True)
        tail = (r.stdout.strip().splitlines() or [""])[-1]
        print(f"[{script.name}] {'ok' if r.returncode == 0 else 'FAIL'}: {tail}")
        if r.returncode != 0:
            print(r.stdout[-2000:], r.stderr[-1000:])
            ok = False
    print("VALIDATE " + ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


# ---------------------------------------------------------------- dashboard
def cmd_dashboard(args):
    build = DASH / "build.py"
    if not build.exists():
        sys.exit("no dashboard/build.py: run the model-dashboard skill to install the dashboard template")
    cmd = [sys.executable, str(build), "--headline", HEADLINE]
    if getattr(args, "no_npm", False):
        cmd.append("--no-npm")
    _run(cmd, REPO, "dashboard/build.py")
    print(f"dashboard complete: open {DASH / 'dist' / 'index.html'}")


def cmd_all(args):
    cmd_build(args)
    cmd_run(args)
    if (DASH / "build.py").exists():
        cmd_dashboard(args)
    cmd_validate(args)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("fetch").set_defaults(fn=cmd_fetch)
    sub.add_parser("build").set_defaults(fn=cmd_build)
    r = sub.add_parser("run")
    r.set_defaults(fn=cmd_run)
    r.add_argument("--only", metavar="M")
    r.add_argument("--from", dest="from_", metavar="M")
    r.add_argument("--with-optional", action="store_true", help="also run OPTIONAL_STEPS")
    v = sub.add_parser("validate")
    v.set_defaults(fn=cmd_validate)
    v.add_argument("--lock", action="store_true")
    v.add_argument("--rtol", type=float, default=1e-6)
    d = sub.add_parser("dashboard")
    d.set_defaults(fn=cmd_dashboard)
    d.add_argument("--no-npm", action="store_true")
    a = sub.add_parser("all")
    a.set_defaults(fn=cmd_all)
    a.add_argument("--no-npm", action="store_true")
    a.add_argument("--with-optional", action="store_true")
    a.set_defaults(only=None, from_=None, lock=False, rtol=1e-6)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
