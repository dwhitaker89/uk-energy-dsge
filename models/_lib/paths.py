"""Repo-relative paths for mechanism notebooks and scripts.

Every notebook starts with the same cell:

    from pathlib import Path
    import sys
    REPO = next(p for p in [Path.cwd().resolve(), *Path.cwd().resolve().parents] if (p / "cli.py").exists())
    sys.path.insert(0, str(REPO))
    from models._lib.paths import outputs_of, processed, raw
    from models._lib.results import write_results
    HERE = REPO / "models" / "<this-mechanism>"
    OUT = HERE / "outputs"

`outputs_of("safety")` is the only sanctioned way to read another mechanism's
outputs, so cross-mechanism dependencies are greppable and cli.py's run order
can be checked against them.
"""
from pathlib import Path

REPO = next(p for p in [Path(__file__).resolve(), *Path(__file__).resolve().parents] if (p / "cli.py").exists())
MODELS = REPO / "models"
DATA = REPO / "data"


def outputs_of(mechanism: str) -> Path:
    """Path to models/<mechanism>/outputs (created if missing)."""
    if not (MODELS / mechanism).is_dir():
        raise FileNotFoundError(f"no such mechanism folder: {MODELS / mechanism}")
    p = MODELS / mechanism / "outputs"
    p.mkdir(exist_ok=True)
    return p


def processed(name: str) -> Path:
    """Path to data/processed/<name> (a mechanism folder or 'shared')."""
    return DATA / "processed" / name


def raw(source: str) -> Path:
    """Path to data/raw/<source>. Raw folders are immutable and carry a manifest.md."""
    p = DATA / "raw" / source
    if not p.is_dir():
        raise FileNotFoundError(f"no such raw source: {p} (add the folder and its manifest.md)")
    return p
