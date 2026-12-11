"""Compare Tagoon Gothic with the approved Tagoon B4 AE R 0.106 ZIP."""

import argparse
from io import BytesIO
from pathlib import Path
from shutil import which
from subprocess import check_output
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps

from build import (
    FAMILY,
    HANGUL,
    PACKAGE_NAME,
    POSTSCRIPT_FAMILY,
    RELEASE_DATE,
    ROOT,
    STYLES,
    STYLESHEET_NAME,
    VERSION,
    stylesheet,
)

SAMPLES = (
    ("ko", "", "AI에게 일을 맡기는 법"),
    ("ko", "", "태근쌤과 함께 배우는 AI · 새로 배우는 재미"),
    ("ko", "", "AI·MCP → 인턴 → 직원 → 파트너 · 07 / 10×"),
    ("ko", "", "태근쌤 태 근 쌤 · 가각 · 꽉 · 맡 · 읽 · 훑"),
    ("ko", "", "의심 + 안목 = 퀄리티 | 안태근 AI·MCP 07 [lab]"),
    ("en", "", "AVATAR To WAVE Wa 0/O 1/l/I fi fl ff é é Å Å"),
    ("en", "kern=0,liga=0", "AVATAR To WAVE Wa 0/O 1/l/I fi fl ff"),
    ("en", "ss01=1,ss05=1,ss06=1,tnum=1", "1469 Il 123.456"),
    ("ja", "", "AIと漢字・かな・カナ"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare_head(approved, release, label):
    changes = {"checkSumAdjustment", "fontRevision", "modified", "macStyle"}
    # The WOFF2 encoder sets bit 11 (lossless transformation) and normalizes loca.
    changes |= {"flags", "indexToLocFormat"} if release.flavor == "woff2" else set()
    expected = {k: v for k, v in vars(approved["head"]).items() if k not in changes}
    actual = {k: v for k, v in vars(release["head"]).items() if k not in changes}
    require(expected == actual, f"{label}: head metrics")
    # head.fontRevision is 16.16 fixed point, so 1.001 is stored as 1.00099...
    require(round(release["head"].fontRevision, 3) == float(VERSION), f"{label}: head version")
    require((approved["head"].flags ^ release["head"].flags) in ({0, 1 << 11} if release.flavor else {0}),
            f"{label}: head flags")


def compare_outlines(approved, release, label):
    old, new = approved["glyf"], release["glyf"]
    order = approved.getGlyphOrder()
    require(order == release.getGlyphOrder(), f"{label}: glyph order")
    for glyph_name in order:
        original, current = old[glyph_name], new[glyph_name]
        require(original.numberOfContours == current.numberOfContours, f"{label}: {glyph_name} contour count")
        require(original.getCoordinates(old) == current.getCoordinates(new), f"{label}: {glyph_name} outline")
        # Compare decoded glyph records, including component transforms and instructions,
        # without the padding and byte encoding that WOFF2 may change.
        require(original.compile(old, recalcBBoxes=False) == current.compile(new, recalcBBoxes=False),
                f"{label}: {glyph_name} glyph data")


def compare_font(approved, release, label, style, weight):
    tables = set(approved.reader.keys())
    require(tables == set(release.reader.keys()), f"{label}: table set")
    for tag in sorted(tables - {"head", "name", "glyf", "loca", "OS/2"}):
        require(approved.getTableData(tag) == release.getTableData(tag), f"{label}: {tag} table")
    compare_head(approved, release, label)
    compare_outlines(approved, release, label)
    cmap = release.getBestCmap()
    require(len(cmap) == 14336 and all(cp in cmap for cp in HANGUL), f"{label}: character coverage")
    require(release["hmtx"].metrics == approved["hmtx"].metrics, f"{label}: horizontal metrics")

    old_os2, new_os2 = vars(approved["OS/2"]).copy(), vars(release["OS/2"]).copy()
    require(vars(old_os2.pop("panose")) == vars(new_os2.pop("panose")), f"{label}: PANOSE")
    require((old_os2.pop("fsSelection") ^ new_os2.pop("fsSelection")) in {0, (1 << 5) | (1 << 6)},
            f"{label}: fsSelection differences")
    require(old_os2 == new_os2 and new_os2["usWeightClass"] == weight and new_os2["fsType"] == 0,
            f"{label}: weight, embedding and OS/2 metrics")
    bold = style == "Bold"
    require(bool(release["head"].macStyle & 1) == bold, f"{label}: macStyle")
    require(release["OS/2"].fsSelection & 0x60 == (0x20 if bold else 0x40), f"{label}: style linking")
    names = release["name"]
    expected = {
        1: FAMILY if style in ("Regular", "Bold") else f"{FAMILY} {style}",
        2: "Bold" if bold else "Regular",
        3: f"{VERSION};{POSTSCRIPT_FAMILY}-{style}",
        4: FAMILY if style == "Regular" else f"{FAMILY} {style}",
        5: f"Version {VERSION}",
        6: f"{POSTSCRIPT_FAMILY}-{style}",
        16: FAMILY,
        17: style,
    }
    for name_id, value in expected.items():
        for platform in ((1, 0, 0), (3, 1, 0x409)):
            record = names.getName(name_id, *platform)
            require(record and record.toUnicode() == value, f"{label}: name ID {name_id} / {platform}")
    for name_id in (0, 7, 8, 9, 13, 14):
        require(names.getDebugName(name_id) == approved["name"].getDebugName(name_id),
                f"{label}: upstream name ID {name_id}")


def merged(data):
    """Apply the same overlap merge as build.py (1.001) to the approved sample."""
    with TTFont(BytesIO(data), recalcTimestamp=False) as font:
        removeOverlaps(font)
        out = BytesIO()
        font.save(out)
    return out.getvalue()


def shape(executable, font_path):
    return [
        check_output([executable, "--no-glyph-names", "--output-format=json",
                      f"--language={language}", f"--features={features}", str(font_path), sample])
        for language, features, sample in SAMPLES
    ]


def verify(reference, release, harfbuzz):
    with ZipFile(reference) as approved, ZipFile(release) as final, TemporaryDirectory() as work:
        require(approved.testzip() is None and final.testzip() is None, "ZIP integrity")
        require(final.read("OFL.txt") == approved.read("OFL.txt"), "OFL text")
        require(final.read(f"web/{STYLESHEET_NAME}") == stylesheet(), "web stylesheet")
        require(all(item.date_time == RELEASE_DATE for item in final.infolist()), "ZIP timestamps")
        folder = Path(work)
        for style, _, weight in STYLES:
            original = merged(approved.read(f"TagoonB4AER-{style}.ttf"))
            ttf = final.read(f"ttf/{POSTSCRIPT_FAMILY}-{style}.ttf")
            woff2 = final.read(f"web/{POSTSCRIPT_FAMILY}-{style}.woff2")
            approved_path, ttf_path, decoded_path = (folder / name for name in ("approved.ttf", "release.ttf", "decoded.ttf"))
            approved_path.write_bytes(original)
            ttf_path.write_bytes(ttf)
            with TTFont(BytesIO(original), checkChecksums=2) as baseline:
                with TTFont(BytesIO(ttf), checkChecksums=2) as font:
                    compare_font(baseline, font, f"{style} TTF", style, weight)
                with TTFont(BytesIO(woff2), recalcTimestamp=False) as font:
                    require(font.flavor == "woff2", f"{style}: WOFF2 wrapper")
                    compare_font(baseline, font, f"{style} WOFF2", style, weight)
                    font.flavor = None
                    font.save(decoded_path)
            expected = shape(harfbuzz, approved_path)
            require(expected == shape(harfbuzz, ttf_path) == shape(harfbuzz, decoded_path),
                    f"{style}: HarfBuzz glyph IDs, clusters or positions")
            print(f"{style} {weight}: 14,757 glyphs, 14,336 mappings, metrics and {len(SAMPLES)} shaping samples match.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Approved TagoonB4-AE-R-Samples.zip")
    parser.add_argument("release", type=Path, nargs="?", default=ROOT / PACKAGE_NAME)
    parser.add_argument("--harfbuzz", default=which("hb-shape"), help="Path to hb-shape")
    args = parser.parse_args()
    if not args.harfbuzz:
        parser.error("hb-shape is required. Install HarfBuzz or pass --harfbuzz.")
    verify(args.reference, args.release, args.harfbuzz)
