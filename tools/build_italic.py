"""Build the italic Cyrillic family from the upright build + Barlow Italic base."""
import sys, math, importlib.util
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

TOOLS = Path("/home/ilja/work/barlow-cyrillic/tools/build_cyrillic.py")
spec = importlib.util.spec_from_file_location("build_cyrillic", TOOLS)
bc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bc)

CYR_RANGES = bc.CYR_RANGES

ITALIC_FILES = {
    "Thin": "ThinItalic", "ExtraLight": "ExtraLightItalic", "Light": "LightItalic",
    "Regular": "Italic", "Medium": "MediumItalic", "SemiBold": "SemiBoldItalic",
    "Bold": "BoldItalic", "ExtraBold": "ExtraBoldItalic", "Black": "BlackItalic",
}


def set_name(font, name_id, value):
    font["name"].setName(value, name_id, 3, 1, 0x409)
    font["name"].removeNames(nameID=name_id, platformID=1)


def build_one(weight, up_path, it_base_path, out_path):
    up = TTFont(up_path)
    it = TTFont(it_base_path)
    up_order = up.getGlyphOrder()
    it_order = list(it.getGlyphOrder())
    it_set = set(it_order)
    ucm = up.getBestCmap()
    icm = it.getBestCmap()
    ugs = up.getGlyphSet()
    igs = it.getGlyphSet()
    uglyf, iglyf = up["glyf"], it["glyf"]
    uhmtx, ihmtx = up["hmtx"], it["hmtx"]

    angle = -it["post"].italicAngle  # positive degrees
    s = math.tan(math.radians(angle))

    # average advance ratios / lsb deltas for caps and lowercase as fallback
    def shared_stats(chars):
        ratios, ldelts = [], []
        for ch in chars:
            gu = ucm.get(ord(ch)); gi = icm.get(ord(ch))
            if not gu or not gi:
                continue
            if (gu not in up_order) or (gi not in it_order):
                continue
            au = uhmtx[gu][0]; ai = ihmtx[gi][0]
            if au:
                ratios.append(ai / au)
            ldelts.append(iglyf[gi].xMin - uglyf[gu].xMin)
        return (sum(ratios) / len(ratios), sum(ldelts) / len(ldelts)) if ratios else (0.95, -10)

    cap_ratio, cap_delta = shared_stats("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    low_ratio, low_delta = shared_stats("abcdefghijklmnopqrstuvwxyz")
    print(f"{weight}: angle {angle} s {s:.4f} cap {cap_ratio:.3f}/{cap_delta:.1f} low {low_ratio:.3f}/{low_delta:.1f}")

    # chars whose glyph is not in the italic base (the 71 new Cyrillic glyphs)
    new_glyphs = [g for g in up_order if g not in it_set]
    # reverse cmap: glyph name -> char
    gchar = {}
    for cp, gn in ucm.items():
        if gn not in gchar:
            gchar[gn] = chr(cp)

    added = []
    for gname in new_glyphs:
        ch = gchar.get(gname)
        gu = gname
        adv_u = uhmtx[gu][0]
        g_u = uglyf[gu]
        is_low = ch.islower() if ch else False
        rep_pair = bc.KERN_MAP.get(ch, ("l", "l") if is_low else ("H", "H"))
        rep = rep_pair[0]
        rg_u = ucm.get(ord(rep)); rg_i = icm.get(ord(rep))
        if rg_u in up_order and rg_i in it_order:
            ratio = ihmtx[rg_i][0] / uhmtx[rg_u][0] if uhmtx[rg_u][0] else (low_ratio if is_low else cap_ratio)
            delta = iglyf[rg_i].xMin - uglyf[rg_u].xMin
        else:
            ratio, delta = (low_ratio, low_delta) if is_low else (cap_ratio, cap_delta)

        rec = DecomposingRecordingPen(ugs)
        ugs[gname].draw(rec)
        p = bc.pathops.Path()
        rec.replay(p.getPen())
        if p.bounds and p.bounds[2] > p.bounds[0]:
            sheared = bc.xf(p, (1, 0, s, 1, 0, 0))
            b = sheared.bounds
            target_lsb = g_u.xMin + delta
            tx = target_lsb - b[0]
            final = bc.xf(sheared, (1, 0, 0, 1, tx, 0))
            pen = TTGlyphPen(None)
            final.draw(pen)
            glyph = pen.glyph()
            glyph.recalcBounds(iglyf)
        else:
            pen = TTGlyphPen(None)
            glyph = pen.glyph()
        adv_i = round(adv_u * ratio)
        iglyf[gname] = glyph
        ihmtx[gname] = (adv_i, glyph.xMin if hasattr(glyph, "xMin") else 0)
        it_order.append(gname)
        added.append(gname)

    it.setGlyphOrder(it_order)
    iglyf.glyphOrder = it_order
    it["maxp"].numGlyphs = len(it_order)
    it["hhea"].numberOfHMetrics = len(ihmtx.metrics)

    # cmap: all Cyrillic mappings from the upright font (shared point at Barlow Italic glyphs)
    for cp, gn in ucm.items():
        if not (0x0301 <= cp <= 0x0301 or 0x0400 <= cp <= 0x045F or cp in (0x0490, 0x0491, 0x04B0, 0x04B1, 0x2116)):
            continue
        if gn not in set(it_order):
            continue
        for t in it["cmap"].tables:
            if t.isUnicode():
                t.cmap[cp] = gn

    # kerning for the new Cyrillic glyphs, from the italic parent Latin kern
    kpairs = bc.add_cyr_kern(it, it_order)

    # names
    family = "Barlow Semi Condensed Cyrillic"
    if weight == "Regular":
        style = "Italic"
        ps = "BarlowSemiCondensedCyrillic-Italic"
    else:
        style = f"{weight} Italic"
        ps = f"BarlowSemiCondensedCyrillic-{weight}Italic"
    for nid, val in {
        1: family, 2: style, 3: f"1.000;TRBY;{ps}", 4: f"{family} {style}",
        5: "Version 1.000", 6: ps, 16: family, 17: style,
    }.items():
        it["name"].removeNames(nameID=nid)
        it["name"].setName(val, nid, 3, 1, 0x409)
        it["name"].setName(val, nid, 1, 0, 0)
    it["OS/2"].fsSelection = (it["OS/2"].fsSelection | 0x01) & ~0x40
    it["head"].macStyle = it["head"].macStyle | 0x02
    it["head"].fontRevision = 1.0

    it.save(out_path)
    w2 = TTFont(out_path)
    w2.flavor = "woff2"
    w2.save(out_path.replace(".ttf", ".woff2"))
    print("saved", out_path, "new", len(added), "kern", kpairs)


if __name__ == "__main__":
    up_path, it_base, out_path, weight = sys.argv[1:5]
    build_one(weight, up_path, it_base, out_path)
