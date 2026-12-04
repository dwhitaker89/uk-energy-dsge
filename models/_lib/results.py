"""Standard header for models/<mechanism>/outputs/results.json.

Two entry points:

    write_results(payload, out_dir)         # notebooks: validate + write, header first
    add_standard_header(path, mechanism)    # migrations: retrofit the header onto a legacy summary JSON

The header keys (HEADER_KEYS) are what cli.py status / validate and dashboard/build.py
rely on. Everything else in the payload is the notebook's own and is written untouched.
See the plugin's model-repo-refactor/references/results-schema.md for the full contract.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

SCHEMA = "results/v1"
HEADER_KEYS = ("schema", "mechanism", "label", "headline", "units", "scenarios", "key_parameters", "status", "generated")
STATUSES = {"draft", "built", "retired", "archived"}
_NUM = (int, float)


def _fail(msg: str) -> None:
    raise ValueError(f"results.json validation failed: {msg}")


def _warn(msg: str) -> None:
    print(f"[results.json warning] {msg}", file=sys.stderr)


def validate_results(d: dict[str, Any]) -> list[str]:
    """Raise ValueError on a malformed header; return a list of soft warnings."""
    warnings: list[str] = []
    for k in HEADER_KEYS:
        if k not in d:
            _fail(f"missing header key `{k}`")
    if d["schema"] != SCHEMA:
        _fail(f"`schema` must be {SCHEMA!r}, got {d['schema']!r}")
    if not isinstance(d["mechanism"], str) or not d["mechanism"]:
        _fail("`mechanism` must be a non-empty string (the folder name)")
    h = d["headline"]
    if not isinstance(h, dict) or "value" not in h or "units" not in h:
        _fail("`headline` must be an object with `value` and `units`")
    if not isinstance(h["value"], _NUM) or isinstance(h["value"], bool):
        _fail("`headline.value` must be numeric")
    if not h["units"]:
        _fail("`headline.units` must be non-empty (carry the basis: currency, price year, welfare/market)")
    if d["units"] != h["units"]:
        _fail("top-level `units` must equal `headline.units`")
    sc = d["scenarios"]
    if not isinstance(sc, dict) or "central" not in sc:
        _fail("`scenarios` must be an object containing `central`")
    for name, s in sc.items():
        if not isinstance(s, dict) or "value" not in s or not isinstance(s["value"], _NUM):
            _fail(f"`scenarios.{name}.value` must be numeric")
    vals = {k: v["value"] for k, v in sc.items()}
    if "low" in vals and "high" in vals and not (vals["low"] <= vals["central"] <= vals["high"]):
        warnings.append(f"scenarios: expected low <= central <= high, got {vals['low']}, {vals['central']}, {vals['high']}")
    kp = d["key_parameters"]
    if not isinstance(kp, list):
        _fail("`key_parameters` must be a list")
    seen: set[str] = set()
    for i, p in enumerate(kp):
        for k in ("name", "label", "value", "units"):
            if k not in p:
                _fail(f"`key_parameters[{i}].{k}` is required")
        if p["name"] in seen:
            _fail(f"`key_parameters[{i}].name` duplicates {p['name']!r}")
        seen.add(p["name"])
        src = p.get("source") or {}
        if not (isinstance(src, dict) and src.get("url")) and not p.get("is_assumption"):
            warnings.append(f"key_parameters[{i}] ({p['name']}): no source.url and is_assumption not set")
    if d["status"] not in STATUSES:
        _fail(f"`status` must be one of {sorted(STATUSES)}")
    for t in d.get("tornado") or []:
        if t.get("parameter") not in seen:
            warnings.append(f"tornado entry {t.get('parameter')!r} is not in key_parameters")
    for i, c in enumerate(d.get("sense_checks") or []):
        if c.get("status") not in ("pass", "warn", "fail"):
            warnings.append(f"sense_checks[{i}].status should be pass / warn / fail, got {c.get('status')!r}")
    return warnings


def _detect_notebook() -> str | None:
    try:
        from IPython import get_ipython  # type: ignore[import-not-found]
        ip = get_ipython()
        if ip is None:
            return None
        p = ip.user_ns.get("__vsc_ipynb_file__") or ip.user_ns.get("__session__")
        return Path(p).name if p else None
    except Exception:
        return None


def _ordered(d: dict[str, Any]) -> dict[str, Any]:
    return {**{k: d[k] for k in HEADER_KEYS}, **{k: v for k, v in d.items() if k not in HEADER_KEYS}}


def write_results(payload: dict[str, Any], out_dir: str | Path, filename: str = "results.json") -> dict[str, Any]:
    """Fill defaults, validate, and write <out_dir>/results.json with the header keys first."""
    d = dict(payload)
    d.setdefault("schema", SCHEMA)
    d.setdefault("label", d.get("mechanism", ""))
    if isinstance(d.get("headline"), dict):
        d.setdefault("units", d["headline"].get("units"))
    d.setdefault("status", "draft")
    d.setdefault("generated", date.today().isoformat())
    d.setdefault("methodology", "methodology.md")
    nb = _detect_notebook()
    if nb and "notebook" not in d:
        d["notebook"] = nb
    for w in validate_results(d):
        _warn(w)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / filename
    out.write_text(json.dumps(_ordered(d), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    return d


def _pick(d: dict[str, Any], *keys: str, prefix: str | None = None):
    for k in keys:
        if k in d:
            return d[k]
    if prefix:
        for k in d:
            if k.startswith(prefix):
                return d[k]
    return None


def add_standard_header(path: str | Path, mechanism: str, status: str = "built", label: str | None = None) -> dict[str, Any]:
    """Retrofit the standard header onto a legacy summary JSON. Idempotent; never alters the body's own keys.

    Best effort: it looks for headline / units / scenarios / assumptions under the names legacy
    notebooks tended to use. Review the result and fix the notebook's export cell to call
    write_results() so the next run produces the header natively.
    """
    path = Path(path)
    body = json.loads(path.read_text())
    headline = body.get("headline")
    if not (isinstance(headline, dict) and "value" in headline):
        cand = _pick(body, "headline_value", "total", "central", prefix="headline")
        if isinstance(cand, dict):
            cand = cand.get("central", next((v for v in cand.values() if isinstance(v, _NUM)), None))
        units = _pick(body, "units", "unit", "currency") or "see methodology.md"
        if isinstance(units, dict):
            units = "; ".join(f"{k}: {v}" for k, v in units.items())
        headline = {"value": cand if isinstance(cand, _NUM) else 0, "units": units, "label": "legacy: check"}
    scenarios = body.get("scenarios")
    if not isinstance(scenarios, dict) or "central" not in scenarios:
        scenarios = {"central": {"value": headline["value"], "params": {}}}
    kp = body.get("key_parameters")
    if not isinstance(kp, list):
        a = body.get("assumptions")
        if isinstance(a, dict):
            kp = [{"name": k, "label": k, "value": v if isinstance(v, _NUM) else 0, "units": "see methodology.md", "is_assumption": True}
                  for k, v in a.items()]
        elif isinstance(a, list):
            kp = [x for x in a if isinstance(x, dict) and {"name", "label", "value", "units"} <= set(x)]
        else:
            kp = []
    header = {
        "schema": SCHEMA,
        "mechanism": mechanism,
        "label": body.get("label") or label or mechanism,
        "headline": headline,
        "units": headline["units"],
        "scenarios": scenarios,
        "key_parameters": kp,
        "status": body.get("status", status),
        "generated": body.get("generated") or body.get("date") or date.today().isoformat(),
    }
    out = {**header, **{k: v for k, v in body.items() if k not in HEADER_KEYS}}
    try:
        for w in validate_results(out):
            _warn(f"{path}: {w}")
    except ValueError as e:
        _warn(f"{path}: header retrofitted but still invalid: {e}")
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


__all__ = ["SCHEMA", "HEADER_KEYS", "STATUSES", "validate_results", "write_results", "add_standard_header"]
