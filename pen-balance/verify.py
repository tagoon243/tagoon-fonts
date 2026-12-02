"""Compare each release TTF and decoded WOFF2 with its adopted outline."""

import argparse
from copy import deepcopy
from hashlib import file_digest, sha256
from pathlib import Path
from shutil import which
from subprocess import check_output
from tempfile import TemporaryDirectory
from unicodedata import normalize
from zipfile import ZipFile

from build import FAMILY, HANGUL, PACKAGE, POSTSCRIPT_FAMILY, ROOT, UPSTREAM, UPSTREAM_SHA256, VERSION, open_font
from weights import STYLES

APPROVED_SHA256 = "4a7b20aa7a538299c126518fd24dd55ddb972a50b647933f601114144ecafae9"
WEIGHT_STUDY_SHA256 = "f51ac6929d039a6bfeff92490404ae7033ed8ea2a3284395a08606c32f60f4ae"
SAMPLES = (
    ("ko", "태근쌤과 함께 배우는 AI"),
    ("ko", "AI에게 일을 맡기는 법"),
    ("ko", "AI·MCP 07 → 인턴, 직원, 파트너 [lab]"),
    ("ko", "가 간 하 한 오 온 도 돈 우 운 그 근"),
    ("ko", "가 힣 똠 뷁 ㅏ ㅎ ㆍ"),
    ("ko", "태근쌤의 하루, 앉 꽃 흩 힣"),
    ("ko", normalize("NFD", "한글을 써요")),
    ("en", "AVATAR To Wa 0123456789 10×"),
    ("ja", "ひらがな カタカナ"),
    ("ko", "漢字와 한글"),
)


def require(condition, description):
    if not condition:
        raise ValueError(description)


def compare_font(approved, actual, style, license_text):
    require(approved.keys() == actual.keys(), "Table inventory")
    order, cmap = approved.getGlyphOrder(), approved.getBestCmap()
    require(len(order) == 18356 and order == actual.getGlyphOrder(), "Glyph order")
    require(len(cmap) == 17616 and all(cp in cmap for cp in HANGUL), "Approved coverage")
    order_set = set(order)
    require(all(glyph != ".notdef" and glyph in order_set for glyph in cmap.values()), "Mapped glyphs")
    for tag in approved.keys():
        if tag not in {"GlyphOrder", "glyf", "loca", "head", "name", "OS/2"}:
            require(approved.getTableData(tag) == actual.getTableData(tag), f"{tag} data")
    expected_os2 = deepcopy(approved["OS/2"])
    expected_os2.fsType = 0
    require(expected_os2.compile(approved) == actual.getTableData("OS/2"), "OS/2 data with installable embedding")
    old_head, new_head = vars(approved["head"]).copy(), vars(actual["head"]).copy()
    if actual.flavor == "woff2":
        # FontTools marks the WOFF2 preprocessing in bit 11 of the decoded head.
        new_head["flags"] &= ~(1 << 11)
    for key in ("checkSumAdjustment", "modified", "fontRevision", "indexToLocFormat"):
        del old_head[key], new_head[key]
    require(old_head == new_head, "Font bounds and units per em")
    require(abs(actual["head"].fontRevision - float(VERSION)) < 1 / 65536, "Font revision")
    require(actual["OS/2"].usWeightClass == STYLES[style][0], "Weight")

    old_glyf, new_glyf = approved["glyf"], actual["glyf"]
    for glyph in order:
        a, b = old_glyf[glyph], new_glyf[glyph]
        require(a.getCoordinates(old_glyf) == b.getCoordinates(new_glyf), f"{glyph} coordinates, contours or flags")
        require(vars(a) == vars(b), f"{glyph} bounds, components or hints")

    regular, bold = style == "Regular", style == "Bold"
    postscript = f"{POSTSCRIPT_FAMILY}-{style}"
    expected_names = {
        1: FAMILY if regular or bold else f"{FAMILY} {style}",
        2: "Bold" if bold else "Regular",
        3: f"{postscript};{VERSION}", 4: FAMILY if regular else f"{FAMILY} {style}",
        5: f"Version {VERSION}", 6: postscript, 13: license_text, 16: FAMILY, 17: style,
    }
    for name_id, value in expected_names.items():
        for platform in ((1, 0, 0), (3, 1, 0x409)):
            record = actual["name"].getName(name_id, *platform)
            require(record and record.toUnicode() == value, f"Name ID {name_id} / {platform}")
    for name_id in (0, 7, 8, 9, 11, 12, 14):
        require(approved["name"].getDebugName(name_id) == actual["name"].getDebugName(name_id),
                f"Upstream name ID {name_id}")


def shape(harfbuzz, font_path, language, sample):
    return check_output([
        harfbuzz, "--no-glyph-names", "--output-format=json",
        f"--language={language}", str(font_path), sample,
    ])


def verify(regular_reference, weight_reference, release, harfbuzz):
    with weight_reference.open("rb") as reference:
        require(file_digest(reference, "sha256").hexdigest() == WEIGHT_STUDY_SHA256, "Weight study 0.101 SHA-256")
    with ZipFile(regular_reference) as adopted, ZipFile(weight_reference) as study, ZipFile(release) as final:
        require(all(archive.testzip() is None for archive in (adopted, study, final)), "ZIP integrity")
        regular = adopted.read(f"{POSTSCRIPT_FAMILY}-Regular.ttf")
        require(sha256(regular).hexdigest() == APPROVED_SHA256, "Approved Balance 0.304 SHA-256")
        require(sha256(final.read(UPSTREAM)).hexdigest() == UPSTREAM_SHA256, "Upstream SHA-256")
        license_data = final.read("OFL.txt")
        require(adopted.read("OFL.txt") == study.read("OFL.txt") == license_data, "OFL text")
        license_text = license_data.decode("utf-8")
        with TemporaryDirectory() as work:
            reference_path, ttf_path, decoded_path = (
                Path(work) / name for name in ("approved.ttf", "release.ttf", "decoded.ttf")
            )
            for style, (weight, _, _) in STYLES.items():
                stem = f"{POSTSCRIPT_FAMILY}-{style}"
                reference = regular if style == "Regular" else study.read(f"ttf/{POSTSCRIPT_FAMILY}Sample-{style}.ttf")
                reference_path.write_bytes(reference)
                ttf_path.write_bytes(final.read(f"ttf/{stem}.ttf"))
                with open_font(reference) as approved, open_font(ttf_path.read_bytes()) as ttf:
                    require(ttf.flavor is None, "TTF format")
                    compare_font(approved, ttf, style, license_text)
                    with open_font(final.read(f"web/{stem}.woff2")) as woff2:
                        require(woff2.flavor == "woff2", "WOFF2 format")
                        compare_font(approved, woff2, style, license_text)
                        woff2.flavor = None
                        woff2.save(decoded_path)
                for language, sample in SAMPLES:
                    expected = shape(harfbuzz, reference_path, language, sample)
                    require(expected == shape(harfbuzz, ttf_path, language, sample)
                            == shape(harfbuzz, decoded_path, language, sample), f"{style} HarfBuzz / {sample}")
                print(f"{style} {weight}: 18,356 glyphs, 17,616 mappings and {len(SAMPLES)} shaping samples match.",
                      flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("regular_reference", type=Path, help="Adopted TagoonPenBalance-Sample.zip")
    parser.add_argument("weight_reference", type=Path, help="Adopted TagoonPenBalance-Weights-Samples.zip")
    parser.add_argument("release", type=Path, nargs="?", default=ROOT / PACKAGE)
    parser.add_argument("--harfbuzz", default=which("hb-shape"), help="Path to hb-shape")
    args = parser.parse_args()
    if not args.harfbuzz:
        parser.error("Install HarfBuzz or pass --harfbuzz.")
    verify(args.regular_reference, args.weight_reference, args.release, args.harfbuzz)
