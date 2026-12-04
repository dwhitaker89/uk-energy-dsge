"""Write the README's chart of the levy reform by income decile, in light and dark versions.

Six small panels on one scale, one for each way of paying for taking the RO and FiT levies off bills: each decile's
consumption, % change from the baseline, average of 2029-30 to 2038-39. The figures are those of the README's
``cbp-levy-deciles`` table (``write_cbp_tables.levy_deciles_frame``, from ``outputs/cbp/years_central.csv``);
each panel's header gives GDP and all households' consumption over the same ten years.
Plain SVG, so the output only changes when the results do. ``tests/test_doc_tables.py`` checks the charts match the
outputs.

    python -I models/levy-reform/write_cbp_charts.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from write_cbp_tables import LEVY_DECILE_ROUTES, levy_deciles_frame, levy_gdp_frame  # noqa: E402

ROOT = HERE.parents[1]
IMG = ROOT / "docs" / "img"

PANEL_TITLES = {  # run -> panel title
    "levies_off_bills__lump_sum": "Own effect (lump-sum tax)",
    "levies_off_bills__vat": "VAT",
    "levies_off_bills__income_tax": "Basic rate of income tax",
    "levies_off_bills__higher_rate": "Higher rate of income tax",
    "levies_off_bills__borrow_then_tax": "Borrow, then basic rate",
    "levies_off_bills__borrow_then_cut": "Borrow, then spending cuts",
}
assert list(PANEL_TITLES) == list(LEVY_DECILE_ROUTES)

THEMES = {  # gain and loss are a validated blue-red pair in each mode
    "light": {
        "surface": "#ffffff",
        "ink": "#191919",
        "ink2": "#666666",
        "grid": "#e7e7e7",
        "axis": "#c2c2c2",
        "gain": "#257de0",
        "loss": "#ec4647",
    },
    "dark": {
        "surface": "#191919",
        "ink": "#efefef",
        "ink2": "#9c9c9c",
        "grid": "#303030",
        "axis": "#474747",
        "gain": "#338ced",
        "loss": "#eb6263",
    },
}

FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
WIDTH, HEIGHT = 960, 640
LEFT, RIGHT, TOP = 64, 16, 104  # plot margins; TOP is where the first row of panels starts
COLS, GAP_X = 3, 28
PANEL_W = (WIDTH - LEFT - RIGHT - GAP_X * (COLS - 1)) / COLS
PLOT_H, HEAD_H, FOOT_H, GAP_Y = 168, 40, 22, 24
ROW_H = HEAD_H + PLOT_H + FOOT_H + GAP_Y
Y_MIN, Y_MAX = -0.34, 0.16  # % change; leaves room for the value labels at the extremes
TICKS = [-0.3, -0.2, -0.1, 0.0, 0.1]
BAR_W, RADIUS = 18.0, 4.0


def minus(text: str) -> str:
    return text.replace("-", "−")


def pct(x: float, places: int = 3) -> str:
    text = f"{x:+.{places}f}"
    return minus(text[1:] if float(text) == 0 else text) + "%"


def tick(x: float) -> str:
    return "0%" if x == 0 else minus(f"{x:+.1f}") + "%"


def bar_path(x: float, base: float, end: float) -> str:
    """A bar from the baseline to its value: square at the baseline, rounded at the data end."""
    h = abs(end - base)
    r = min(RADIUS, h, BAR_W / 2)
    w = BAR_W
    if h < 0.05:
        return ""
    if end < base:  # grows up
        return (
            f"M{x:.1f},{base:.1f}V{end + r:.1f}Q{x:.1f},{end:.1f} {x + r:.1f},{end:.1f}"
            f"H{x + w - r:.1f}Q{x + w:.1f},{end:.1f} {x + w:.1f},{end + r:.1f}V{base:.1f}Z"
        )
    return (  # grows down
        f"M{x:.1f},{base:.1f}V{end - r:.1f}Q{x:.1f},{end:.1f} {x + r:.1f},{end:.1f}"
        f"H{x + w - r:.1f}Q{x + w:.1f},{end:.1f} {x + w:.1f},{end - r:.1f}V{base:.1f}Z"
    )


def text(x: float, y: float, s: str, size: int, fill: str, anchor: str = "start", weight: int = 400) -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"'
        + (f' font-weight="{weight}"' if weight != 400 else "")
        + f">{escape(s)}</text>"
    )


def chart(mode: str) -> str:
    t = THEMES[mode]
    m, g = levy_deciles_frame(), levy_gdp_frame()
    title = "Taking the RO and FiT levies off bills: who gains depends on who pays"
    subtitle = "Each income decile's consumption, % change from the baseline, average of 2029-30 to 2038-39"
    desc = "; ".join(
        f"{PANEL_TITLES[run]}: "
        + ", ".join(f"decile {j} {pct(m.loc[run, f'cq_{j}'])}" for j in range(1, 11))
        + f", all households {pct(m.loc[run, 'c'])}, GDP {pct(g.loc[run, 'gdp_10y_pct'])}"
        for run in m.index
    )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}"'
        f' role="img" aria-labelledby="title desc" font-family="{FONT}">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(subtitle)}. {escape(desc)}.</desc>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{t["surface"]}"/>',
        text(16, 30, title, 17, t["ink"], weight=600),
        text(16, 52, subtitle, 13, t["ink2"]),
    ]
    # legend: colour and bar direction both carry the sign
    lx, ly = 16, 74
    for key, label in (("gain", "Higher consumption"), ("loss", "Lower consumption")):
        out.append(f'<rect x="{lx}" y="{ly}" width="12" height="12" rx="2" fill="{t[key]}"/>')
        out.append(text(lx + 18, ly + 10.5, label, 12, t["ink2"]))
        lx += 18 + 7.2 * len(label) + 20

    def y_of(v: float, top: float) -> float:
        return top + (Y_MAX - v) / (Y_MAX - Y_MIN) * PLOT_H

    for i, run in enumerate(m.index):
        row, col = divmod(i, COLS)
        x0 = LEFT + col * (PANEL_W + GAP_X)
        top = TOP + row * ROW_H + HEAD_H
        out.append(text(x0, top - 24, PANEL_TITLES[run], 13, t["ink"], weight=600))
        header = f"GDP {pct(g.loc[run, 'gdp_10y_pct'])} \u00b7 consumption {pct(m.loc[run, 'c'])}"
        out.append(text(x0, top - 8, header, 12, t["ink2"]))
        for v in TICKS:  # hairline grid; the zero line is the baseline
            y = y_of(v, top)
            colour = t["axis"] if v == 0 else t["grid"]
            out.append(f'<line x1="{x0:.1f}" x2="{x0 + PANEL_W:.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{colour}"/>')
            if col == 0:
                out.append(text(x0 - 8, y + 4, tick(v), 11, t["ink2"], anchor="end"))
        base = y_of(0.0, top)
        slot = PANEL_W / 10
        values = [float(m.loc[run, f"cq_{j}"]) for j in range(1, 11)]
        extreme = max(range(10), key=lambda k: abs(values[k]))
        for k, v in enumerate(values):
            bx = x0 + k * slot + (slot - BAR_W) / 2
            end = y_of(v, top)
            path = bar_path(bx, base, end)
            if path:
                out.append(f'<path d="{path}" fill="{t["gain" if v > 0 else "loss"]}"/>')
            cx = bx + BAR_W / 2
            out.append(text(cx, top + PLOT_H + 15, str(k + 1), 11, t["ink2"], anchor="middle"))
            if k == extreme:  # one value label per panel: its largest effect, kept inside the panel at the ends
                ly_ = end - 6 if v > 0 else end + 15
                lx_, anchor = {0: (bx, "start"), 9: (bx + BAR_W, "end")}.get(k, (cx, "middle"))
                out.append(text(lx_, ly_, pct(v), 11, t["ink"], anchor=anchor))
    out.append(text(LEFT, HEIGHT - 12, "Income decile: 1 has the lowest incomes, 10 the highest", 12, t["ink2"]))
    out.append(
        text(
            WIDTH - RIGHT,
            HEIGHT - 12,
            "Source: models/levy-reform/outputs/cbp/ (years_central.csv, summary_central.csv)",
            12,
            t["ink2"],
            anchor="end",
        )
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def charts() -> dict[Path, str]:
    """Each chart file and the SVG it should hold."""
    return {IMG / f"levy-deciles-{mode}.svg": chart(mode) for mode in THEMES}


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    for path, svg in charts().items():
        old = path.read_text() if path.exists() else None
        path.write_text(svg)
        print(f"{path.relative_to(ROOT)}: {'unchanged' if old == svg else 'written'}.")


if __name__ == "__main__":
    main()
