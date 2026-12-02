"""Rebuild Tagoon Pen Balance from the bundled Nanum Barun Pen Regular TTF."""

import argparse
from array import array
from calendar import timegm
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program
from weights import STYLES, apply_weights

ROOT = Path(__file__).resolve().parent
FAMILY = "Tagoon Pen Balance"
VERSION = "1.101"
POSTSCRIPT_FAMILY = "TagoonPenBalance"
PACKAGE = f"TagoonPenBalance-{VERSION}.zip"
UPSTREAM = "source/NanumBarunpenR.ttf"
UPSTREAM_SHA256 = "01572c12d227904e6589be61f985b4d63f23e1a1a2696b838ebcd25257f35a65"
RELEASE_DATE = (2026, 12, 2, 0, 0, 0)
HANGUL = range(0xAC00, 0xD7A4)
OPEN_SYLLABLES = HANGUL[::28]


def contour_ranges(ends):
    return zip([0] + [end + 1 for end in ends], ends)


def remove_hinting(glyph):
    glyph.program = Program()
    glyph.program.fromBytecode([])


def soften_strokes(font):
    """Reproduce the ㅏ and ㅎ edits from the Pen Soft study."""
    glyf, cmap = font["glyf"], font.getBestCmap()
    for mode, syllables in (
        ("ㅏ", (cp for cp in HANGUL if (cp - HANGUL.start) // 28 % 21 == 0)),
        ("ㅎ", (cp for cp in HANGUL if (cp - HANGUL.start) // 588 == 18)),
    ):
        for cp in syllables:
            glyph = glyf[cmap[cp]]
            points, ends, _ = glyph.getCoordinates(glyf)
            candidates = []
            for start, end in contour_ranges(ends):
                xs, ys = zip(*points[start : end + 1])
                x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
                if mode == "ㅏ":
                    match = x0 > 420 and x1 > 680 and 175 <= x1 - x0 <= 355 and y1 - y0 > 387 and y1 > 720
                else:
                    match = 100 <= x1 - x0 <= 345 and 48 <= y1 - y0 <= 125 and y0 > 649 and x1 < 630
                if match:
                    candidates.append((start, end, x0, x1, y0, y1))
            (start, end, x0, x1, y0, y1), = candidates
            for index in range(start, end + 1):
                x, y = points[index]
                if mode == "ㅏ":
                    t = max(0, (x - (x0 + 0.35 * (x1 - x0))) / (0.65 * (x1 - x0)))
                    points[index] = x, y + round(14 * t * t * (3 - 2 * t))
                else:
                    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                    points[index] = round(cx + 0.84 * (x - cx)), round(cy + 1.06 * (y - cy) + 0.035 * (x - cx))
            remove_hinting(glyph)


def widen_and_lower_hangul(font):
    """Apply the Pen Air proportions to all modern precomposed syllables."""
    glyf, cmap, metrics = font["glyf"], font.getBestCmap(), font["hmtx"].metrics
    for label in dict.fromkeys(cmap[cp] for cp in HANGUL):
        glyph = glyf[label]
        if glyph.isComposite():
            raise ValueError(f"Expected a simple Hangul glyph: {label}")
        width, lsb = metrics[label]
        advance = round(width * 1.095)
        offset = (advance - width * 1.054) / 2
        points, _, _ = glyph.getCoordinates(glyf)
        for index, (x, y) in enumerate(points):
            points[index] = round(x * 1.054 + offset), round(320 + (y - 320) * 0.895)
        metrics[label] = advance, round(lsb * 1.054 + offset)
        remove_hinting(glyph)


def compact_open_syllables(font):
    """Rebuild the Pen Open comparison shapes from the ㄴ-coda syllables."""
    glyf, cmap, metrics = font["glyf"], font.getBestCmap(), font["hmtx"].metrics
    for cp in OPEN_SYLLABLES:
        label, base_label = cmap[cp], cmap[cp + 4]
        glyph, base = glyf[label], glyf[base_label]
        points, ends, flags = base.getCoordinates(glyf)
        paths = []
        coda_count = 0
        for start, end in contour_ranges(ends):
            contour = list(points[start : end + 1])
            xs, ys = zip(*contour)
            if min(ys) == base.yMin and min(ys) < -50 and max(ys) < 250 and max(xs) - min(xs) > 315:
                coda_count += 1
            else:
                paths.append((contour, flags[start : end + 1]))
        if coda_count != 1:
            raise ValueError(f"Expected one ㄴ coda for {chr(cp)}: {coda_count}")
        levels = [y for contour, _ in paths for _, y in contour]
        dy = round(320 - (min(levels) + max(levels)) / 2)
        advance = metrics[label][0]
        dx = round((advance - metrics[base_label][0]) / 2)
        outline, outline_flags, outline_ends = [], array("B"), []
        for contour, bits in paths:
            outline.extend((x + dx, y + dy) for x, y in contour)
            outline_flags.extend(bits)
            outline_ends.append(len(outline) - 1)
        if any(bit & 0x40 for bit in outline_flags):
            outline_flags = array("B", (bit & ~0x40 for bit in outline_flags))
            outline_flags[0] |= 0x40
        glyph.coordinates = GlyphCoordinates(outline)
        glyph.endPtsOfContours = outline_ends
        glyph.numberOfContours = len(outline_ends)
        glyph.flags = outline_flags
        metrics[label] = advance, min(x for x, _ in outline)
        remove_hinting(glyph)


def balance_open_syllables(font, compact):
    """Use Pen Open's vertical bounds as the guide for the Balance 0.304 edit."""
    cmap, glyf, compact_glyf = font.getBestCmap(), font["glyf"], compact["glyf"]
    for cp in OPEN_SYLLABLES:
        vowel = (cp - HANGUL.start) // 28 % 21
        if vowel in {8, 12, 18}:  # ㅗ, ㅛ, ㅡ
            continue
        label = cmap[cp]
        glyph, guide = glyf[label], compact_glyf[label]
        lower, upper = glyph.yMin, glyph.yMax
        bottom_ratio, top_ratio = (0.17, 0.15) if vowel in {13, 17} else (0.33, 0.42)
        low = round(lower + (guide.yMin - lower) * bottom_ratio)
        high = round(upper + (guide.yMax - upper) * top_ratio)
        if not 0 < high - low < upper - lower:
            raise ValueError(f"Expected a shorter outline at U+{cp:04X}")
        scale = (high - low) / (upper - lower)
        points, _, _ = glyph.getCoordinates(glyf)
        for index, (x, y) in enumerate(points):
            points[index] = x, round(low + (y - lower) * scale)
        remove_hinting(glyph)


def set_release_metadata(font, style, license_text):
    weight, _, panose_weight = STYLES[style]
    postscript = f"{POSTSCRIPT_FAMILY}-{style}"
    bold = style == "Bold"
    regular = style == "Regular"
    names = font["name"]
    updates = {
        1: FAMILY if bold or regular else f"{FAMILY} {style}",
        2: "Bold" if bold else "Regular",
        3: f"{postscript};{VERSION}",
        4: FAMILY if regular else f"{FAMILY} {style}",
        5: f"Version {VERSION}",
        6: postscript,
        10: "Modified Nanum Barun Pen Regular. Optical balance for open Hangul syllables and four weights.",
        13: license_text,
        14: "https://help.naver.com/service/30016/contents/18088?lang=ko&osType=PC",
        16: FAMILY,
        17: style,
    }
    removed = updates.keys() | {18, 20, 21, 22, 25}
    seen, keep = set(), []
    for record in names.names:
        key = record.platformID, record.platEncID, record.langID, record.nameID
        if record.nameID not in removed and key not in seen:
            keep.append(record)
            seen.add(key)
    names.names = keep
    for name_id, value in updates.items():
        names.setName(value, name_id, 3, 1, 0x409)
        names.setName(value, name_id, 1, 0, 0)
    font["head"].fontRevision = float(VERSION)
    font["head"].modified = timegm(RELEASE_DATE) + 2082844800  # OpenType epoch starts in 1904.
    font["head"].macStyle = (font["head"].macStyle & ~1) | bold
    os2 = font["OS/2"]
    os2.usWeightClass = weight
    os2.fsType = 0  # Allow installable embedding under the release's SIL OFL 1.1.
    os2.panose.bWeight = panose_weight
    os2.fsSelection = (os2.fsSelection & ~0x60) | (0x20 if bold else 0x40 if regular else 0)


def font_bytes(font):
    result = BytesIO()
    font.save(result)
    return result.getvalue()


def open_font(data):
    return TTFont(BytesIO(data), recalcTimestamp=False, checkChecksums=2)


def make_regular(upstream):
    with open_font(upstream) as font:
        soften_strokes(font)
        widen_and_lower_hangul(font)
        air = font_bytes(font)
    # Save and reopen each study so that outline bounds are rebuilt as in the original workflow.
    with open_font(air) as font:
        compact_open_syllables(font)
        compact = font_bytes(font)
    with open_font(air) as font, open_font(compact) as guide:
        balance_open_syllables(font, guide)
        return font_bytes(font)


def build(output):
    upstream = (ROOT / UPSTREAM).read_bytes()
    if sha256(upstream).hexdigest() != UPSTREAM_SHA256:
        raise ValueError(f"Unexpected source revision: {UPSTREAM}")
    regular = make_regular(upstream)
    license_text = (ROOT / "OFL.txt").read_text(encoding="utf-8")
    files = {UPSTREAM: upstream}
    with ExitStack() as stack:
        fonts = {style: stack.enter_context(open_font(regular)) for style in STYLES}
        base = fonts["Regular"]
        apply_weights(base, {style: font for style, font in fonts.items() if style != "Regular"})
        for style, font in fonts.items():
            stem = f"{POSTSCRIPT_FAMILY}-{style}"
            set_release_metadata(font, style, license_text)
            ttf = font_bytes(font)
            files[f"ttf/{stem}.ttf"] = ttf
            with open_font(ttf) as web:
                web.flavor = "woff2"
                files[f"web/{stem}.woff2"] = font_bytes(web)
            print(f"{style} TTF and WOFF2 built", flush=True)

    for name in ("OFL.txt", "README.md", "build.py", "weights.py", "verify.py", "requirements.txt",
                 "web/tagoon-pen-balance.css", "web/specimen.html"):
        files[name] = (ROOT / name).read_bytes()
    output.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        if not name.startswith(("ttf/", "web/")):
            continue
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    with ZipFile(output / PACKAGE, "w") as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name, RELEASE_DATE)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    print(output / PACKAGE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT)
    build(parser.parse_args().output_dir.resolve())
