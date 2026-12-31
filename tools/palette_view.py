#!/usr/bin/env python3
"""Render a color CSV as an HTML swatch sheet, for judging colors by eye.

Usage (from the project root):
    python3 -I src/palette_view.py <colors.csv> <out.html>

Expected columns: palette_id, palette_name, role, color_name, hex, use_on_cards.
Rows are grouped by palette_id (in file order). If palette_id is missing, all rows
form one palette. Each palette shows a strip of its colors, then a card per color.

Stdlib only. Open the output file in a browser.
"""
import csv
import html
import pathlib
import re
import sys

HEX_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")


def normalize_hex(value, row_number):
    match = HEX_RE.match(value.strip())
    if not match:
        raise ValueError(f"row {row_number}: bad hex value {value!r}")
    return "#" + match.group(1).upper()


def text_color(hex_value):
    """Black or white text, whichever reads better on the swatch."""
    r, g, b = (int(hex_value[i:i + 2], 16) for i in (1, 3, 5))
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#000" if luminance > 140 else "#fff"


def load_palettes(path):
    """Return an ordered dict of palette_id -> {"name": str, "rows": [dict]}."""
    palettes = {}
    with open(path, newline="", encoding="utf-8") as f:
        for number, row in enumerate(csv.DictReader(f), start=2):
            key = (row.get("palette_id") or "").strip() or "palette"
            name = (row.get("palette_name") or "").strip() or key
            row["hex"] = normalize_hex(row.get("hex") or "", number)
            palette = palettes.setdefault(key, {"name": name, "rows": []})
            palette["rows"].append(row)
    return palettes


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 24px; background: #fff; color: #222; }}
  h1 {{ font-size: 22px; margin-bottom: 4px; }}
  h2 {{ font-size: 18px; margin: 36px 0 8px; }}
  .strip {{ display: flex; height: 64px; border: 1px solid #999; }}
  .strip div {{ flex: 1; }}
  .cards {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; margin-top: 12px; }}
  .card {{ border: 1px solid #ccc; border-radius: 6px; overflow: hidden; }}
  .chip {{ height: 110px; display: flex; align-items: flex-end; padding: 8px; box-sizing: border-box; }}
  .chip span {{ font-weight: 600; }}
  .meta {{ padding: 8px; font-size: 13px; line-height: 1.4; }}
  .meta .hex {{ font-family: ui-monospace, monospace; }}
  .meta .role {{ color: #666; }}
</style>
</head>
<body>
<h1>{title}</h1>
{sections}
</body>
</html>
"""

SECTION = """<h2>{name} <small>({palette_id})</small></h2>
<div class="strip">{strip}</div>
<div class="cards">{cards}</div>
"""


def render(palettes, title):
    sections = []
    for palette_id, palette in palettes.items():
        strip = "".join(
            f'<div style="background:{row["hex"]}" title="{html.escape(row["color_name"])}"></div>'
            for row in palette["rows"]
        )
        cards = []
        for row in palette["rows"]:
            hex_value = row["hex"]
            cards.append(
                f'<div class="card">'
                f'<div class="chip" style="background:{hex_value};color:{text_color(hex_value)}">'
                f'<span>{html.escape(row["color_name"])}</span></div>'
                f'<div class="meta">'
                f'<div class="hex">{hex_value}</div>'
                f'<div class="role">{html.escape(row.get("role") or "")}</div>'
                f'<div>{html.escape(row.get("use_on_cards") or "")}</div>'
                f"</div></div>"
            )
        sections.append(
            SECTION.format(
                name=html.escape(palette["name"]),
                palette_id=html.escape(palette_id),
                strip=strip,
                cards="".join(cards),
            )
        )
    return PAGE.format(title=html.escape(title), sections="\n".join(sections))


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: palette_view.py <colors.csv> <out.html>")
    src, out = sys.argv[1], sys.argv[2]
    palettes = load_palettes(src)
    title = "Color palettes: " + ", ".join(p["name"] for p in palettes.values())
    out_path = pathlib.Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render(palettes, title), encoding="utf-8")
    total = sum(len(p["rows"]) for p in palettes.values())
    print(f"wrote {out} with {len(palettes)} palettes, {total} colors")


if __name__ == "__main__":
    main()
