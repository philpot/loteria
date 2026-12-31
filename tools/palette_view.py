#!/usr/bin/env python3
"""Render a color CSV as an HTML swatch sheet, for judging colors by eye.

Usage (from the project root):
    python3 -I tools/palette_view.py
        Renders every CSV in tools/palette_data/ to artifacts/palette_view_<name>.html.
    python3 -I tools/palette_view.py <colors.csv> <out.html>
        Renders one file to the given path.

Expected columns: palette_id, palette_name, role, color_name, hex, use_on_cards.
Rows are grouped by palette_id (in file order). If palette_id is missing, all rows
form one palette. Each palette shows a schematic scene painted with its colors
(matched by role name, or by hue when the role names differ), then a card per color.

Stdlib only. Open the output file in a browser.
"""
import colorsys
import csv
import html
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DATA_DIR = HERE / "palette_data"
ARTIFACT_DIR = HERE.parent / "artifacts"

HEX_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")

# Scene slot -> role name to look for first. Palettes that use other role names
# get their slots picked by color instead (see scene_colors).
SLOT_ROLES = {
    "background": "background",
    "sky": "sky_blue",
    "sun": "sunny_yellow",
    "halo": "true_orange",
    "hill": "deep_green",
    "grass": "soft_green",
    "brown": "outline_dark",
    "maroon": "rich_accent",
}

# Target hue (degrees) for the slots that are matched by color.
SLOT_HUE = {"sky": 210, "sun": 50, "halo": 25, "hill": 130, "grass": 100, "maroon": 350}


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


def hsl(hex_value):
    """Return (hue in degrees, saturation, lightness) for a #RRGGBB value."""
    r, g, b = (int(hex_value[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360, s, l


def hue_distance(hex_value, target):
    """Degrees from the target hue. Near-grays get a large penalty, since their hue is meaningless."""
    h, s, _ = hsl(hex_value)
    distance = abs(h - target) % 360
    distance = min(distance, 360 - distance)
    return distance + (90 if s < 0.15 else 0)


def scene_colors(rows):
    """Pick one color per scene slot. Role names are used when present; otherwise by color."""
    by_role = {row["role"].strip(): row["hex"] for row in rows if row.get("role")}
    colors = [row["hex"] for row in rows]
    chosen = {slot: by_role[role] for slot, role in SLOT_ROLES.items() if role in by_role}
    if "background" not in chosen:
        chosen["background"] = max(colors, key=lambda c: hsl(c)[2])
    if "brown" not in chosen:
        chosen["brown"] = min(colors, key=lambda c: hsl(c)[2])
    for slot, target in SLOT_HUE.items():
        if slot in chosen:
            continue
        used = set(chosen.values())
        pool = [c for c in colors if c not in used] or colors
        chosen[slot] = min(pool, key=lambda c: hue_distance(c, target))
    return chosen


def scene_svg(colors):
    """Schematic scene: sky, sun, hills, lawn, brown house, tree, flowers."""
    sky = colors["sky"]
    cloud = colors["background"]
    sun = colors["sun"]
    halo = colors["halo"]
    hill = colors["hill"]
    grass = colors["grass"]
    brown = colors["brown"]
    maroon = colors["maroon"]
    tree = colors["hill"]
    return f"""<svg viewBox="0 0 320 200" width="100%" role="img" aria-label="Schematic scene">
  <rect width="320" height="200" fill="{sky}"/>
  <ellipse cx="70" cy="40" rx="30" ry="12" fill="{cloud}"/>
  <ellipse cx="90" cy="34" rx="20" ry="10" fill="{cloud}"/>
  <ellipse cx="170" cy="28" rx="22" ry="9" fill="{cloud}"/>
  <circle cx="262" cy="46" r="34" fill="{halo}"/>
  <circle cx="262" cy="46" r="24" fill="{sun}"/>
  <path d="M0 130 Q80 92 160 124 T320 116 V200 H0 Z" fill="{hill}"/>
  <rect x="0" y="150" width="320" height="50" fill="{grass}"/>
  <rect x="58" y="96" width="110" height="72" fill="{brown}"/>
  <polygon points="48,100 113,52 178,100" fill="{maroon}" stroke="{brown}" stroke-width="2"/>
  <rect x="136" y="122" width="20" height="46" fill="{maroon}"/>
  <rect x="78" y="116" width="26" height="22" fill="{cloud}" stroke="{maroon}" stroke-width="2"/>
  <rect x="216" y="116" width="12" height="52" fill="{brown}"/>
  <circle cx="222" cy="104" r="30" fill="{tree}"/>
  <circle cx="30" cy="180" r="5" fill="{maroon}"/>
  <circle cx="50" cy="186" r="5" fill="{halo}"/>
  <circle cx="200" cy="184" r="5" fill="{maroon}"/>
  <circle cx="290" cy="178" r="5" fill="{halo}"/>
</svg>"""


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 24px; background: #fff; color: #222; }}
  h1 {{ font-size: 22px; margin-bottom: 4px; }}
  h2 {{ font-size: 18px; margin: 36px 0 8px; }}
  .scene {{ max-width: 480px; border: 1px solid #999; }}
  .scene svg {{ display: block; }}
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
<div class="scene">{scene}</div>
<div class="cards">{cards}</div>
"""


def render(palettes, title):
    sections = []
    for palette_id, palette in palettes.items():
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
                scene=scene_svg(scene_colors(palette["rows"])),
                cards="".join(cards),
            )
        )
    return PAGE.format(title=html.escape(title), sections="\n".join(sections))


def build(src, out):
    palettes = load_palettes(src)
    title = "Color palettes: " + ", ".join(p["name"] for p in palettes.values())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(palettes, title), encoding="utf-8")
    total = sum(len(p["rows"]) for p in palettes.values())
    print(f"wrote {out} with {len(palettes)} palettes, {total} colors")


def main():
    args = sys.argv[1:]
    if not args:
        sources = sorted(DATA_DIR.glob("*.csv"))
        if not sources:
            sys.exit(f"no CSV files in {DATA_DIR}")
        jobs = [(path, ARTIFACT_DIR / f"palette_view_{path.stem}.html") for path in sources]
    elif len(args) == 2:
        jobs = [(pathlib.Path(args[0]), pathlib.Path(args[1]))]
    else:
        sys.exit("usage: palette_view.py [<colors.csv> <out.html>]")
    for src, out in jobs:
        build(src, out)


if __name__ == "__main__":
    main()
