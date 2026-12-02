"""Reproduce the Thin, SemiBold and Bold outlines adopted from the 0.101 study."""

from collections import Counter

import pathops
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

# Weight class, nominal offset per edge, and PANOSE weight.
STYLES = {
    "Thin": (100, -14, 2),
    "Regular": (400, 0, 5),
    "SemiBold": (600, 11, 7),
    "Bold": (700, 21, 8),
}


def contour_areas(path):
    return sorted((contour.clockwise, contour.area) for contour in path.contours if contour.area >= 6)


def offset_path(base, base_areas, distance):
    border = pathops.Path(base)
    border.stroke(abs(distance) * 2, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    border.convertConicsToQuads(0.4)
    operation = pathops.PathOp.UNION if distance > 0 else pathops.PathOp.DIFFERENCE
    new = pathops.op(base, border, operation, clockwise=True)
    areas = contour_areas(new)
    if len(areas) != len(base_areas):
        return None
    # Reject visible fragments and collapsed counters before rounding to TrueType units.
    for (old_direction, old_area), (new_direction, new_area) in zip(base_areas, areas):
        if new_direction != old_direction or new_area < max(6, 0.24 * old_area):
            return None
    if (new.area - base.area) * distance <= 0 or not areas:
        return None
    pen = TTGlyphPen(None)
    new.draw(Cu2QuPen(pen, max_err=0.5))
    glyph = pen.glyph()
    if glyph.numberOfContours == 0:
        return None
    return glyph


def choose_offset(base, areas, distance):
    for multiplier in (1, 0.8, 0.65, 0.5, 0.35, 0.2, 0.1):
        candidate = distance * multiplier
        if abs(candidate) < 0.75:
            continue
        try:
            glyph = offset_path(base, areas, candidate)
        except pathops.PathOpsError:
            continue
        if glyph is not None:
            return glyph, candidate
    return None, 0


def apply_weights(base, fonts):
    """Modify the three supplied fonts in place, leaving Regular as the outline reference."""
    glyf, metrics = base["glyf"], base["hmtx"].metrics
    totals = {style: Counter() for style in fonts}
    for name in base.getGlyphOrder():
        original = glyf[name]
        if original.numberOfContours == 0:
            continue
        outline = pathops.Path()
        original.draw(outline.getPen(), glyf)
        try:
            outline = pathops.simplify(outline, clockwise=True)
            areas = contour_areas(outline)
        except pathops.PathOpsError:
            for total in totals.values():
                total["kept"] += 1
            continue
        bold, bold_distance = choose_offset(outline, areas, STYLES["Bold"][1])
        thin, thin_distance = choose_offset(outline, areas, STYLES["Thin"][1])
        semi, semi_distance = choose_offset(outline, areas, min(STYLES["SemiBold"][1], bold_distance * 0.58))
        for style, glyph, distance in (("Thin", thin, thin_distance), ("SemiBold", semi, semi_distance),
                                       ("Bold", bold, bold_distance)):
            if glyph is None:
                totals[style]["kept"] += 1
                continue
            font = fonts[style]
            glyph.recalcBounds(font["glyf"])
            font["glyf"][name] = glyph
            font["hmtx"].metrics[name] = metrics[name][0], glyph.xMin
            totals[style]["target" if distance == STYLES[style][1] else "adjusted"] += 1
    for style, font in fonts.items():
        extrema = [glyph for glyph in font["glyf"].glyphs.values() if getattr(glyph, "numberOfContours", 0)]
        os2 = font["OS/2"]
        os2.usWinAscent = max(os2.usWinAscent, max(g.yMax for g in extrema))
        os2.usWinDescent = max(os2.usWinDescent, -min(g.yMin for g in extrema))
        print(style, dict(totals[style]), flush=True)
