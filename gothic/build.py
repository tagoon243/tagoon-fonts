"""Rebuild the static Tagoon Gothic family from the bundled Pretendard Variable TTF."""

import argparse
from array import array
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
from unicodedata import name
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent
FAMILY = "Tagoon Gothic"
POSTSCRIPT_FAMILY = FAMILY.replace(" ", "")
VERSION = "1.001"
PACKAGE_NAME = f"{POSTSCRIPT_FAMILY}-{VERSION}.zip"
STYLESHEET_NAME = FAMILY.lower().replace(" ", "-") + ".css"
RELEASE_DATE = (2026, 12, 5, 0, 0, 0)
UPSTREAM = "source/PretendardVariable.ttf"
UPSTREAM_SHA256 = "3090ccde0442bb347aa7685d9ba8b17436a60682df6e8f92a9a670de14056e22"
STYLES = (
    ("Regular", 450, 400),
    ("Medium", 545, 500),
    ("SemiBold", 645, 600),
    ("Bold", 745, 700),
    ("ExtraBold", 845, 800),
)
HANGUL = range(0xAC00, 0xD7A4)


def contours(ends):
    return zip([0] + [end + 1 for end in ends], ends)


def replace_outline(glyph, points, ends, flags):
    glyph.numberOfContours = len(ends)
    glyph.coordinates = GlyphCoordinates(points)
    glyph.endPtsOfContours = list(ends)
    glyph.flags = array("B", (flag & ~0xC0 for flag in flags))
    if any(flag & 0x40 for flag in flags):
        glyph.flags[0] |= 0x40
    glyph.program = Program()
    glyph.program.fromBytecode([])


def round_a_terminal(points, ends, flags):
    points = list(points)
    rightmost = max(x for x, _ in points)
    matches = []
    for start, stop in contours(ends):
        contour = points[start : stop + 1]
        for index, (x, y) in enumerate(contour):
            before = (index - 1) % len(contour)
            after = (index + 1) % len(contour)
            if x != rightmost or not all(flags[start + j] & 1 for j in (before, index, after)):
                continue
            left, bottom = sorted((contour[before], contour[after]), key=lambda point: point[0])
            if left[1] == y and 210 <= x - left[0] <= 530 and bottom[0] == x and 70 <= y - bottom[1] <= 290:
                curve = [(x - 82, y), (x, y), (x, y - 49)]
                if contour[before] == bottom:
                    curve.reverse()
                matches.append((start + index, curve))
    (index, curve), = matches
    return (
        points[:index] + curve + points[index + 1 :],
        [end + 2 if end >= index else end for end in ends],
        list(flags[:index]) + [1, 0, 1] + list(flags[index + 1 :]),
    )


def find_ae_arm(points, ends, flags):
    rectangles = []
    for start, stop in contours(ends):
        contour = list(points[start : stop + 1])
        if len(contour) != 4 or not all(flag & 1 for flag in flags[start : stop + 1]):
            continue
        xs, ys = zip(*contour)
        x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
        if set(contour) == {(x1, y1), (x1, y2), (x2, y1), (x2, y2)}:
            rectangles.append((start, stop, x1, x2, y1, y2))
    stems = [(x1, x2, y1, y2) for _, _, x1, x2, y1, y2 in rectangles
             if x1 > 820 and y2 - y1 >= 650 and y2 > 1350]
    matches = []
    for start, stop, x1, x2, y1, y2 in rectangles:
        if not (80 <= y2 - y1 <= 310 and 200 <= x2 - x1 <= 550):
            continue
        for left_min, left_max, left_bottom, left_top in stems:
            for right_min, right_max, right_bottom, right_top in stems:
                if (left_min < x1 < left_max < right_min < x2 < right_max
                        and max(left_bottom, right_bottom) < y1
                        and min(left_top, right_top) > y2 + 62):
                    matches.append((start, stop, left_max, right_min))
    match, = matches
    return match


def round_ae_junctions(glyph, glyf):
    points, ends, flags = glyph.getCoordinates(glyf)
    start, stop, left, right = find_ae_arm(points, ends, flags)
    arm = list(points[start : stop + 1])
    xs, ys = zip(*arm)
    x_min, x_max, y_min, y_max = min(xs), max(xs), min(ys), max(ys)
    gap = right - left
    radius = min(round(0.22 * gap), round(0.18 * (y_max - y_min)))
    if not 0 < 2 * radius < gap:
        raise ValueError(f"Invalid ㅐ junction radius {radius} for gap {gap}")
    diagonal = round(radius / sqrt(2))
    tangent = round(radius * (sqrt(2) - 1))

    # Two quadratic segments approximate a quarter-circle at each junction.
    right_curve = [
        (right - radius, y_max),
        (right - radius + tangent, y_max),
        (right - radius + diagonal, y_max + radius - diagonal),
        (right, y_max + radius - tangent),
        (right, y_max + radius),
    ]
    left_curve = [(left + right - x, y) for x, y in reversed(right_curve)]
    top = [(x_min, y_max + radius)] + left_curve + right_curve + [(x_max, y_max + radius)]
    top_flags = [1, 1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 1]
    index = arm.index((x_min, y_max))
    if arm[(index + 1) % 4] == (x_max, y_max):
        outline = [(x_max, y_min), (x_min, y_min)] + top
    else:
        outline = [(x_min, y_min), (x_max, y_min)] + top[::-1]
        top_flags.reverse()
    replace_outline(
        glyph,
        list(points[:start]) + outline + list(points[stop + 1 :]),
        [end + len(outline) - len(arm) if end >= stop else end for end in ends],
        list(flags[:start]) + [1, 1] + top_flags + list(flags[stop + 1 :]),
    )


def draw_outlines(font):
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    metrics = font["hmtx"].metrics
    hangul = {cmap[cp]: cp for cp in HANGUL}
    latin = {label for cp, label in cmap.items()
             if name(chr(cp), "").startswith("LATIN ") or ord("0") <= cp <= ord("9")}
    # Cache the original composite geometry before editing shared components.
    composites = {label: glyf[label].getCoordinates(glyf, round=round)
                  for label in font.getGlyphOrder() if glyf[label].isComposite()}
    for label in sorted(hangul.keys() | latin):
        glyph = glyf[label]
        points, ends, flags = composites[label] if label in composites else glyph.getCoordinates(glyf)
        x_scale, y_scale = (1.017, 1) if label in hangul else (1.05, 1.075)
        if label in hangul and ((hangul[label] - 0xAC00) // 28) % 21 == 0:
            points, ends, flags = round_a_terminal(points, ends, flags)
        scaled = [(round(x * x_scale), round(y * y_scale)) for x, y in points]
        replace_outline(glyph, scaled, ends, flags)
        advance, lsb = metrics[label]
        metrics[label] = (round(advance * x_scale), round(lsb * x_scale))
    for label, (points, ends, flags) in composites.items():
        glyph = glyf[label]
        if label not in latin and glyph.getCoordinates(glyf, round=round)[0] != points:
            replace_outline(glyph, points, ends, flags)
    # The approved ㅐ treatment operates in the scaled B4 coordinate system.
    for cp in HANGUL:
        if ((cp - 0xAC00) // 28) % 21 == 1:
            round_ae_junctions(glyf[cmap[cp]], glyf)
    for char, field in (("x", "sxHeight"), ("H", "sCapHeight")):
        setattr(font["OS/2"], field, max(y for _, y in glyf[cmap[ord(char)]].coordinates))


def set_release_metadata(font, style, weight):
    if "STAT" in font:
        del font["STAT"]
    bold = style == "Bold"
    legacy_family = FAMILY if style in ("Regular", "Bold") else f"{FAMILY} {style}"
    ps_name = f"{POSTSCRIPT_FAMILY}-{style}"
    updates = {
        1: legacy_family,
        2: "Bold" if bold else "Regular",
        3: f"{VERSION};{ps_name}",
        4: FAMILY if style == "Regular" else f"{FAMILY} {style}",
        5: f"Version {VERSION}",
        6: ps_name,
        10: f"{FAMILY} is based on Pretendard Variable v1.3.9 and implements the approved B4 two-sided ae junctions with overlapping contours merged.",
        16: FAMILY,
        17: style,
    }
    table = font["name"]
    replaced = set(updates) | {18, 20, 21, 22, 25}
    unique = {}
    for record in table.names:
        if record.nameID not in replaced:
            key = (record.platformID, record.platEncID, record.langID, record.nameID)
            unique.setdefault(key, record)
    table.names = list(unique.values())
    for name_id, value in updates.items():
        table.setName(value, name_id, 3, 1, 0x409)
        table.setName(value, name_id, 1, 0, 0)

    os2 = font["OS/2"]
    os2.usWeightClass = weight
    os2.fsSelection = (os2.fsSelection & ~((1 << 5) | (1 << 6))) | (1 << (5 if bold else 6))
    head = font["head"]
    head.macStyle = (head.macStyle & ~1) | bold
    head.fontRevision = float(VERSION)
    epoch = datetime(1904, 1, 1, tzinfo=timezone.utc)
    head.modified = int((datetime(*RELEASE_DATE, tzinfo=timezone.utc) - epoch).total_seconds())


def build_font(upstream, style, source_weight, weight):
    with TTFont(BytesIO(upstream), recalcTimestamp=False) as font:
        instantiateVariableFont(font, {"wght": source_weight}, inplace=True)
        draw_outlines(font)
        drawn = BytesIO()
        font.save(drawn)
    # 1.001: Pretendard draws strokes as overlapping contours. Fills look the same,
    # but outline rendering (CSS text-stroke) shows the inner seams, so merge them.
    # Merge from the saved 1.000 outlines so verify.py can repeat it on the approved sample.
    with TTFont(BytesIO(drawn.getvalue()), recalcTimestamp=False) as font:
        removeOverlaps(font)
        set_release_metadata(font, style, weight)
        data = BytesIO()
        font.save(data)
    with TTFont(BytesIO(data.getvalue()), recalcTimestamp=False) as web_font:
        web_font.flavor = "woff2"
        compressed = BytesIO()
        web_font.save(compressed)
    return data.getvalue(), compressed.getvalue()


def stylesheet():
    rules = [f"/*! {FAMILY} · SIL Open Font License 1.1 · see OFL.txt */"]
    for style, _, weight in STYLES:
        rules.append(
            "@font-face {\n"
            f"  font-family: '{FAMILY}';\n"
            f"  src: url('./{POSTSCRIPT_FAMILY}-{style}.woff2') format('woff2');\n"
            "  font-style: normal;\n"
            f"  font-weight: {weight};\n"
            "  font-display: swap;\n"
            "}"
        )
    return ("\n\n".join(rules) + "\n").encode()


def build_release():
    upstream = (ROOT / UPSTREAM).read_bytes()
    if sha256(upstream).hexdigest() != UPSTREAM_SHA256:
        raise ValueError(f"{UPSTREAM} does not match Pretendard Variable v1.3.9")
    members = {relative: (ROOT / relative).read_bytes() for relative in
               ("README.md", "OFL.txt", "build.py", "verify.py", "requirements.txt", UPSTREAM)}
    members[f"web/{STYLESHEET_NAME}"] = stylesheet()
    for style, source_weight, weight in STYLES:
        ttf, woff2 = build_font(upstream, style, source_weight, weight)
        members[f"ttf/{POSTSCRIPT_FAMILY}-{style}.ttf"] = ttf
        members[f"web/{POSTSCRIPT_FAMILY}-{style}.woff2"] = woff2
        print(f"{style} {weight}: {len(ttf):,} bytes TTF, {len(woff2):,} bytes WOFF2")

    bundle = BytesIO()
    with ZipFile(bundle, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for relative, contents in sorted(members.items()):
            member = ZipInfo(relative, RELEASE_DATE)
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, contents, compress_type=ZIP_DEFLATED, compresslevel=9)
    return bundle.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / PACKAGE_NAME)
    options = parser.parse_args()
    package = build_release()
    with TemporaryDirectory(dir=options.output.parent) as work:
        staged = Path(work) / options.output.name
        staged.write_bytes(package)
        staged.replace(options.output)
    print(options.output)
