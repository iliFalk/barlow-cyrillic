import os
import pathops
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen

SRC = os.environ.get("PLEX_CONDENSED_BOLD", "IBMPlexSansCondensed-Bold.woff2")
OUT = os.environ.get("PLEX_CONDENSED_OUT", "IBMPlexSansCondensed-{}.ttf")
CYR_RANGES = [(0x0400, 0x045F), (0x0490, 0x0491), (0x04B0, 0x04B1)]


def in_cyr(cp):
    return any(a <= cp <= b for a, b in CYR_RANGES)


def make(style, width):
    f = TTFont(SRC)
    f.flavor = None
    cm = f.getBestCmap()
    gs = f.getGlyphSet()
    glyf = f["glyf"]
    hmtx = f["hmtx"]
    cap = pathops.LineCap.BUTT_CAP
    join = pathops.LineJoin.ROUND_JOIN
    for cp, gname in list(cm.items()):
        if not in_cyr(cp):
            continue
        if glyf[gname].isComposite():
            continue
        rec = DecomposingRecordingPen(gs)
        gs[gname].draw(rec)
        p = pathops.Path()
        rec.replay(p.getPen())
        if not p.bounds or p.bounds[2] <= p.bounds[0]:
            continue
        stroke = pathops.Path()
        p.draw(stroke.getPen())
        stroke.stroke(width, cap, join, 4.0)
        stroke.convertConicsToQuads(0.5)
        if stroke.clockwise != p.clockwise:
            stroke.reverse()
        out = pathops.Path()
        pathops.union([p, stroke], out.getPen())
        shifted = pathops.Path()
        out.draw(TransformPen(shifted.getPen(), (1, 0, 0, 1, width / 2, 0)))
        pen = TTGlyphPen(None)
        shifted.draw(pen)
        g = pen.glyph()
        g.recalcBounds(glyf)
        glyf[gname] = g
        adv, lsb = hmtx[gname]
        hmtx[gname] = (adv + round(width), g.xMin)
    # clean stale head bounds etc. recalculated at save
    f["name"].setName(f"IBM Plex Sans Condensed {style}", 4, 3, 1, 0x409)
    f["name"].setName(f"IBMPlexSansCondensed-{style}", 6, 3, 1, 0x409)
    out = OUT.format(style)
    f.save(out)
    print("saved", out, width)


if __name__ == "__main__":
    make("ExtraBold", 30)
    make("Black", 55)
