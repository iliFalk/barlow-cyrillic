"""Barlow Semi Condensed Cyrillic — v3 pilot (parts from Barlow Latin letters).

Straight Cyrillic letters are built from Barlow's own stems, bars and bowls
(H, T, b, C, K, 3). Diamond letters keep mirrored Barlow forms (N -> И, R -> Я);
the rest of the Cyrillic set comes from IBM Plex Sans Condensed, scaled to the
Barlow metric and offset to the Barlow stem width.
"""
import sys
import pathops
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

CYR_RANGES = [(0x0301, 0x0301), (0x0400, 0x045F), (0x0490, 0x0491), (0x04B0, 0x04B1), (0x2116, 0x2116)]

DIRECT = {
    0x0410: "A", 0x0412: "B", 0x0415: "E", 0x041A: "K", 0x041C: "M", 0x041D: "H",
    0x041E: "O", 0x0420: "P", 0x0421: "C", 0x0422: "T", 0x0423: "Y", 0x0425: "X",
    0x0430: "a", 0x0435: "e", 0x043E: "o", 0x0440: "p", 0x0441: "c", 0x0443: "y", 0x0445: "x",
    0x0406: "I", 0x0456: "i", 0x0408: "J", 0x0458: "j",
    0x0405: "S", 0x0455: "s", 0x0407: "Ï", 0x0457: "ï",
}
DIRECT_CP = {0x0401: 0x00CB, 0x0451: 0x00EB}
DIRECT_CHAR = {0x0417: "3"}  # Cyrillic З = Barlow digit 3

# code points built from Barlow parts below
BUILT_CAPS = "ГПШЩЦЬЪЫБЭЖЮ"
BUILT_LOWER = "гпшщцьъыэюжф"
BUILT = {0x0418, 0x0419, 0x042F} | {ord(c) for c in BUILT_CAPS + BUILT_LOWER}
EXT_BUILT = "ЄєЎўҐґЃѓЌќЉљЊњЏџ"
BUILT |= {ord(c) for c in EXT_BUILT}


def in_ranges(cp):
    return any(a <= cp <= b for a, b in CYR_RANGES)


def rect(x0, y0, x1, y1):
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo((x0, y0))
    pen.lineTo((x1, y0))
    pen.lineTo((x1, y1))
    pen.lineTo((x0, y1))
    pen.closePath()
    return p


def xf(path, m):
    out = pathops.Path()
    path.draw(TransformPen(out.getPen(), m))
    return out


def mirror(path, axis_x):
    """Mirror about x = axis_x and restore the winding so the shape stays filled."""
    out = xf(path, (-1, 0, 0, 1, 2 * axis_x, 0))
    out.reverse()
    return out


def uni(*paths):
    if len(paths) > 1:
        target = paths[0].clockwise
        norm = []
        for p in paths:
            if p.clockwise != target:
                q = pathops.Path()
                p.draw(q.getPen())
                q.reverse()
                p = q
            norm.append(p)
        paths = norm
    out = pathops.Path()
    pathops.union(list(paths), out.getPen())
    return out


def diff(a, b):
    out = pathops.Path()
    pathops.difference([a], [b], out.getPen())
    return out


def fit_bbox(path, x0, y0, x1, y1):
    bx0, by0, bx1, by1 = path.bounds
    sx = (x1 - x0) / (bx1 - bx0) if bx1 > bx0 else 1
    sy = (y1 - y0) / (by1 - by0) if by1 > by0 else 1
    return xf(path, (sx, 0, 0, sy, x0 - sx * bx0, y0 - sy * by0))


def fit_x(path, x0, x1):
    bx0, _, bx1, _ = path.bounds
    sx = (x1 - x0) / (bx1 - bx0) if bx1 > bx0 else 1
    return xf(path, (sx, 0, 0, 1, x0 - sx * bx0, 0))




K_CURVE = 0.5523


def d_bowl(x_left, y_bot, x_right, y_top, wall_t, wall_b, wall_r, hole_left):
    """Cyrillic D-shaped bowl: flat top/bottom from the stem, rounded right side, D-shaped counter."""
    w = x_right - x_left
    h = y_top - y_bot
    rx = max(8, min(round(0.53 * 1.24 * w), round(0.60 * h)))
    ry = max(8, min(round(0.27 * 1.24 * h), round(0.44 * h)))

    def outline(x0, x1, yb, yt, rxx, ryy):
        import math
        p = pathops.Path()
        pen = p.getPen()
        pen.moveTo((x0, yt))
        pen.lineTo((x1 - rxx, yt))
        steps = 16
        for i in range(1, steps + 1):
            a = 0.5 * math.pi * i / steps
            pen.lineTo((x1 - rxx + rxx * math.sin(a), yt - ryy + ryy * math.cos(a)))
        pen.lineTo((x1, yb + ryy))
        for i in range(1, steps + 1):
            a = 0.5 * math.pi * i / steps
            pen.lineTo((x1 - rxx + rxx * math.cos(a), yb + ryy - ryy * math.sin(a)))
        pen.lineTo((x0, yb))
        pen.closePath()
        return p

    outer = outline(x_left, x_right, y_bot, y_top, rx, ry)
    hx0 = hole_left
    hx1 = x_right - wall_r
    hyb = y_bot + wall_b
    hyt = y_top - wall_t
    hw = hx1 - hx0
    hh = hyt - hyb
    if hw < 20 or hh < 20:
        return outer
    irx = max(8, min(rx - wall_r, hw // 2 - 1))
    iry = max(8, min(ry - wall_t, hh // 2 - 1))
    hole = outline(hx0, hx1, hyb, hyt, irx, iry)
    return diff(outer, hole)


def hook(x_edge, depth, t, r, curl):
    """Descender tail: vertical stroke from y=0 down to -depth, turning inward at the bottom.

    curl = -1 turns left (outer edge x_edge is the right edge);
    curl = +1 turns right (outer edge x_edge is the left edge).
    """
    t = min(t, 0.7 * depth)
    r = max(r, t / 2 + 6)
    r = min(r, depth - t / 2 - 6)
    r = max(r, t / 2 + 1)
    r_out = r + t / 2
    r_in = r - t / 2
    cy = -depth + r_out
    x_c = x_edge - t / 2 if curl < 0 else x_edge + t / 2
    cx = x_c - r if curl < 0 else x_c + r
    steps = 14
    pts = []
    if curl < 0:
        pts.append((x_edge, 0))
        pts.append((x_edge, cy))
        for i in range(1, steps + 1):
            a = -0.5 * 3.141592653589793 * i / steps
            pts.append((cx + r_out * __import__("math").cos(a), cy + r_out * __import__("math").sin(a)))
        for i in range(steps - 1, -1, -1):
            a = -0.5 * 3.141592653589793 * i / steps
            pts.append((cx + r_in * __import__("math").cos(a), cy + r_in * __import__("math").sin(a)))
        pts.append((x_edge - t, 0))
    else:
        pts.append((x_edge, 0))
        pts.append((x_edge, cy))
        for i in range(1, steps + 1):
            a = 3.141592653589793 + 0.5 * 3.141592653589793 * i / steps
            pts.append((cx + r_out * __import__("math").cos(a), cy + r_out * __import__("math").sin(a)))
        for i in range(steps - 1, -1, -1):
            a = 3.141592653589793 + 0.5 * 3.141592653589793 * i / steps
            pts.append((cx + r_in * __import__("math").cos(a), cy + r_in * __import__("math").sin(a)))
        pts.append((x_edge + t, 0))
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo(pts[0])
    for q in pts[1:]:
        pen.lineTo(q)
    pen.closePath()
    return p


def set_name(font, name_id, value):
    font["name"].setName(value, name_id, 3, 1, 0x409)
    font["name"].removeNames(nameID=name_id, platformID=1)



# ---- Cyrillic kerning -------------------------------------------------------
# Each Cyrillic glyph is mapped to a pair of Latin representatives: the Latin
# letter whose left-side profile it shares and whose right-side profile it shares.
# The kern value for a Cyrillic pair is the parent Barlow kern value of the two
# representative Latin glyphs. Pairs already kerned by the parent are left alone.
KERN_MAP = {
    "А": ("A", "A"), "Б": ("P", "T"), "В": ("B", "B"), "Г": ("H", "T"),
    "Д": ("A", "N"), "Е": ("E", "E"), "Ё": ("E", "E"), "Ж": ("X", "X"),
    "З": ("S", "S"), "И": ("H", "H"), "Й": ("H", "H"), "К": ("K", "K"),
    "Л": ("A", "A"), "М": ("M", "M"), "Н": ("H", "H"), "О": ("O", "O"),
    "П": ("H", "H"), "Р": ("P", "P"), "С": ("C", "C"), "Т": ("T", "T"),
    "У": ("Y", "Y"), "Ф": ("O", "O"), "Х": ("X", "X"), "Ц": ("H", "L"),
    "Ч": ("Y", "H"), "Ш": ("H", "H"), "Щ": ("H", "L"), "Ъ": ("H", "O"),
    "Ы": ("H", "O"), "Ь": ("H", "O"), "Э": ("O", "O"), "Ю": ("H", "O"),
    "Я": ("O", "R"),
    "а": ("a", "a"), "б": ("b", "b"), "в": ("l", "o"), "г": ("l", "t"),
    "д": ("a", "a"), "е": ("e", "e"), "ё": ("e", "e"), "ж": ("x", "x"),
    "з": ("s", "s"), "и": ("l", "l"), "й": ("l", "l"), "к": ("k", "k"),
    "л": ("a", "a"), "м": ("m", "m"), "н": ("l", "l"), "о": ("o", "o"),
    "п": ("l", "l"), "р": ("p", "p"), "с": ("c", "c"), "т": ("t", "t"),
    "у": ("y", "y"), "ф": ("o", "o"), "х": ("x", "x"), "ц": ("l", "l"),
    "ч": ("l", "l"), "ш": ("l", "l"), "щ": ("l", "l"), "ъ": ("l", "o"),
    "ы": ("l", "o"), "ь": ("l", "o"), "э": ("o", "o"), "ю": ("l", "o"),
    "я": ("o", "a"),
    "Є": ("O", "C"), "є": ("o", "c"), "І": ("I", "I"), "і": ("i", "i"),
    "Ї": ("I", "I"), "ї": ("i", "i"), "Ґ": ("H", "T"), "ґ": ("l", "t"),
    "Ў": ("Y", "Y"), "ў": ("y", "y"), "Ђ": ("H", "O"), "ђ": ("h", "o"),
    "Ћ": ("H", "O"), "ћ": ("h", "o"), "Љ": ("A", "O"), "љ": ("a", "o"),
    "Њ": ("H", "O"), "њ": ("l", "o"), "Џ": ("H", "H"), "џ": ("l", "l"),
    "Ѕ": ("S", "S"), "ѕ": ("s", "s"), "Ј": ("J", "J"), "ј": ("j", "j"),
    "Ѓ": ("H", "T"), "ѓ": ("l", "t"), "Ќ": ("K", "K"), "ќ": ("k", "k"),
}


def _unwrap_pos(st):
    return getattr(st, "ExtSubTable", st)


def _kern_value(font, g1name, g2name):
    """Total parent kern between two glyph names, or None when no lookup covers the pair."""
    gpos = font["GPOS"].table
    kern_lookups = set()
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == "kern":
            kern_lookups.update(fr.Feature.LookupListIndex)
    total = 0
    covered = False
    for li in sorted(kern_lookups):
        lk = gpos.LookupList.Lookup[li]
        if lk.LookupType not in (2, 9):
            continue
        for raw in lk.SubTable:
            st = _unwrap_pos(raw)
            if not hasattr(st, "Format"):
                continue
            if st.Format == 1:
                cov = st.Coverage.glyphs
                if g1name not in cov:
                    continue
                ps = st.PairSet[cov.index(g1name)]
                for rec in ps.PairValueRecord:
                    if rec.SecondGlyph == g2name:
                        covered = True
                        if rec.Value1 is not None and hasattr(rec.Value1, "XAdvance"):
                            total += rec.Value1.XAdvance
            elif st.Format == 2:
                if g1name not in st.Coverage.glyphs:
                    continue
                covered = True
                k1 = st.ClassDef1.classDefs.get(g1name, 0)
                k2 = st.ClassDef2.classDefs.get(g2name, 0)
                if k1 < len(st.Class1Record) and k2 < len(st.Class1Record[0].Class2Record):
                    rec = st.Class1Record[k1].Class2Record[k2]
                    if rec.Value1 is not None and hasattr(rec.Value1, "XAdvance"):
                        total += rec.Value1.XAdvance
    return total if covered else None


def add_cyr_kern(font, gorder):
    from fontTools.ttLib.tables import otTables as ot
    gpos = font["GPOS"].table
    cm = font["cmap"].getBestCmap()
    reps = {}
    for ch, (lr, rr) in KERN_MAP.items():
        g = cm.get(ord(ch))
        lrep_glyph = cm.get(ord(lr))
        rrep_glyph = cm.get(ord(rr))
        if g and lrep_glyph and rrep_glyph:
            reps[ch] = (g, lrep_glyph, rrep_glyph)
    pairs = {}
    for ch1, (g1, l1, r1) in reps.items():
        for ch2, (g2, l2, r2) in reps.items():
            if g1 == g2 and ch1 != ch2:
                pass
            existing = _kern_value(font, g1, g2)
            if existing:
                continue
            v = _kern_value(font, r1, l2)
            if v:
                pairs.setdefault(g1, {})[g2] = v
    if not pairs:
        return 0
    order = {gn: i for i, gn in enumerate(gorder)}
    cov_glyphs = sorted(pairs, key=lambda g: order.get(g, 0))
    sub = ot.PairPos()
    sub.Format = 1
    sub.Coverage = ot.Coverage()
    sub.Coverage.glyphs = cov_glyphs
    sub.ValueFormat1 = 4
    sub.ValueFormat2 = 0
    sub.PairSet = []
    for g1 in cov_glyphs:
        ps = ot.PairSet()
        ps.PairValueRecord = []
        for g2 in sorted(pairs[g1], key=lambda g: order.get(g, 0)):
            rec = ot.PairValueRecord()
            rec.SecondGlyph = g2
            vr = ot.ValueRecord()
            vr.XAdvance = pairs[g1][g2]
            rec.Value1 = vr
            rec.Value2 = None
            ps.PairValueRecord.append(rec)
        ps.PairValueCount = len(ps.PairValueRecord)
        sub.PairSet.append(ps)
    sub.PairSetCount = len(sub.PairSet)

    lk = ot.Lookup()
    lk.LookupType = 2
    lk.LookupFlag = 8
    lk.SubTable = [sub]
    lk.SubTableCount = 1
    gpos.LookupList.Lookup.append(lk)
    new_index = len(gpos.LookupList.Lookup) - 1
    gpos.LookupList.LookupCount = len(gpos.LookupList.Lookup)
    seen = set()
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == "kern" and id(fr.Feature) not in seen:
            seen.add(id(fr.Feature))
            fr.Feature.LookupListIndex.append(new_index)
            fr.Feature.LookupCount = len(fr.Feature.LookupListIndex)
    return sum(len(v) for v in pairs.values())


def main():
    barlow_path, donor_path, out_path, style = sys.argv[1:5]
    ref_path = sys.argv[5] if len(sys.argv) >= 6 else donor_path
    font = TTFont(barlow_path)
    donor = TTFont(donor_path)
    ref_donor = TTFont(ref_path)
    def mean_adv(font_, chars):
        cm_ = font_.getBestCmap(); h_ = font_["hmtx"]
        vals = [h_[cm_[ord(c)]][0] for c in chars if ord(c) in cm_]
        return sum(vals) / len(vals) if vals else 1.0
    dxf_cap = mean_adv(donor, "ABCDEFGHIJKLMNOPQRSTUVWXYZ") / mean_adv(ref_donor, "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    dxf_low = mean_adv(donor, "abcdefghijklmnopqrstuvwxyz") / mean_adv(ref_donor, "abcdefghijklmnopqrstuvwxyz")
    bcm, dcm = font.getBestCmap(), donor.getBestCmap()
    fglyf, gorder = font["glyf"], list(font.getGlyphOrder())
    hmtx = font["hmtx"]
    dglyphset = donor.getGlyphSet()
    bgs = font.getGlyphSet()

    def bpath(name):
        rec = DecomposingRecordingPen(bgs)
        bgs[name].draw(rec)
        p = pathops.Path()
        rec.replay(p.getPen())
        return p

    def dpath(dname, sx, ysc, ydy=0.0):
        rec = DecomposingRecordingPen(dglyphset)
        dglyphset[dname].draw(rec)
        p = pathops.Path()
        rec.replay(TransformPen(p.getPen(), (sx, 0, 0, ysc, 0, ydy)))
        return p

    def bbox_of(path):
        return path.bounds

    def adv_mean(chars):
        vals = []
        for ch in chars:
            g = bcm.get(ord(ch))
            if g:
                vals.append(hmtx[g][0])
        return sum(vals) / len(vals)

    sl = adv_mean("abcdefghijklmnopqrstuvwxyz") / (
        sum(donor["hmtx"][dcm[ord(c)]][0] for c in "abcdefghijklmnopqrstuvwxyz") / 26)
    sf = adv_mean("ABCDEFGHIJKLMNOPQRSTUVWXYZ") / (
        sum(donor["hmtx"][dcm[ord(ch)]][0] for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ") / 26)
    sy = font["OS/2"].sCapHeight / donor["OS/2"].sCapHeight
    C = int(font["OS/2"].sCapHeight)
    X = int(fglyf[bcm[ord("o")]].yMax)

    def stems(gname):
        g = fglyf[gname]
        coords, ends, flags = g.getCoordinates(fglyf)
        xs = set()
        start = 0
        for e in ends:
            cont = coords[start:e + 1]
            start = e + 1
            n = len(cont)
            for i in range(n):
                x1, y1 = cont[i]
                x2, y2 = cont[(i + 1) % n]
                if x1 == x2 and abs(y2 - y1) > 150:
                    xs.add(round(x1))
        return sorted(xs)

    hs = stems(bcm[ord("H")])
    sw = hs[1] - hs[0]
    # horizontal bar thickness from T
    tg = fglyf[bcm[ord("T")]]
    coords, ends, flags = tg.getCoordinates(fglyf)
    ys = set()
    start = 0
    for e in ends:
        cont = coords[start:e + 1]
        start = e + 1
        n = len(cont)
        for i in range(n):
            x1, y1 = cont[i]
            x2, y2 = cont[(i + 1) % n]
            if y1 == y2 and abs(x2 - x1) > 80:
                ys.add(round(y1))
    top_ys = [y for y in ys if y > C * 0.4]
    hb = C - min(top_ys) if top_ys else round(sw * 0.87)
    dec = round(150 * sy)
    desc_l = round(140 * sy)
    # ---- normalise the donor stroke and vertical metrics -----------------
    def donor_ref_stem():
        g = donor["glyf"][dcm[ord("н")]]
        coords, ends, flags = g.getCoordinates(donor["glyf"])
        verts = set()
        st = 0
        for e in ends:
            pts = coords[st:e + 1]
            st = e + 1
            for i in range(len(pts)):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
                if abs(x1 - x2) < 3 and abs(y1 - y2) > 80:
                    verts.add(round((x1 + x2) / 2))
        vs = sorted(verts)
        return vs[1] - vs[0]

    d_stem = donor_ref_stem()
    deficit = sw - d_stem * sl
    if deficit > 0.5:
        extra = deficit / sl
        dgs = donor.getGlyphSet()
        dglyf = donor["glyf"]
        for cp in list(dcm):
            if not in_ranges(cp):
                continue
            gn = dcm[cp]
            if dglyf[gn].isComposite():
                continue
            rec = DecomposingRecordingPen(dgs)
            dgs[gn].draw(rec)
            p = pathops.Path(); rec.replay(p.getPen())
            if not p.bounds or p.bounds[2] <= p.bounds[0]:
                continue
            st = pathops.Path(); p.draw(st.getPen())
            st.stroke(extra, pathops.LineCap.BUTT_CAP, pathops.LineJoin.ROUND_JOIN, 4.0)
            st.convertConicsToQuads(0.5)
            if st.clockwise != p.clockwise:
                st.reverse()
            out = pathops.Path(); pathops.union([p, st], out.getPen())
            pen = TTGlyphPen(None); out.draw(pen)
            g = pen.glyph(); g.recalcBounds(dglyf)
            dglyf[gn] = g
            adv, lsb = donor["hmtx"][gn]; donor["hmtx"][gn] = (adv, g.xMin)
        dglyphset = donor.getGlyphSet()
    gH = donor["glyf"][dcm[ord("H")]]
    dH_min, dH_max = gH.yMin, gH.yMax
    gN = donor["glyf"][dcm[ord("н")]]
    dL_min, dL_max = gN.yMin, gN.yMax
    sy_cap = C / (dH_max - dH_min)
    sy_low = X / (dL_max - dL_min)
    dy_cap = -dH_min * sy_cap
    dy_low = -dL_min * sy_low
    print(f"{style}: C={C} X={X} sw={sw} hb={hb} sl={sl:.4f} sf={sf:.4f} sy_cap={sy_cap:.4f} sy_low={sy_low:.4f}")

    # ---- direct mappings ------------------------------------------------
    for cp, ch in DIRECT.items():
        gname = bcm[ord(ch)]
        for t in font["cmap"].tables:
            if t.isUnicode():
                t.cmap[cp] = gname
    for cp, src in DIRECT_CP.items():
        gname = bcm[src]
        for t in font["cmap"].tables:
            if t.isUnicode():
                t.cmap[cp] = gname
    for cp, ch in DIRECT_CHAR.items():
        gname = bcm[ord(ch)]
        for t in font["cmap"].tables:
            if t.isUnicode():
                t.cmap[cp] = gname

    added = []

    def add_path_glyph(gname, path, adv):
        pen = TTGlyphPen(None)
        path.draw(pen)
        glyph = pen.glyph()
        glyph.recalcBounds(fglyf)
        fglyf[gname] = glyph
        hmtx[gname] = (round(adv), glyph.xMin)
        gorder.append(gname)
        added.append(gname)
        if gname.startswith("uni"):
            cp = int(gname[3:], 16)
            for t in font["cmap"].tables:
                if t.isUnicode():
                    t.cmap[cp] = gname

    # Barlow bowls
    b_full = bpath(bcm[ord("b")])
    b_clip = diff(b_full, rect(-500, X + 1, 2000, 2000))          # lowercase ь (stem + bowl to X)
    bx0 = bbox_of(b_full)[0]
    b_bowl = diff(b_clip, rect(bx0 - 50, -100, bx0 + sw, X + 10))  # bowl only, starts at stem edge
    bx = bbox_of(b_bowl)
    # C and K, k
    C_path = bpath(bcm[ord("C")])
    c_path = bpath(bcm[ord("c")])
    K_path = bpath(bcm[ord("K")])
    O_path = bpath(bcm[ord("O")])
    o_path = bpath(bcm[ord("o")])

    BOWL_TOP_CAP = round(418 * C / 700)
    BOWL_TOP_LOW = max(round(332 * X / 514), 2 * hb + 65)
    BOWL_BOT = 0

    def make_bowl(stem_x, x_right, y_top):
        return d_bowl(stem_x + sw - 2, BOWL_BOT, x_right, y_top, hb, hb, sw, stem_x + sw)

    def with_bowl(stem_x, x_right, adv, bowl_top):
        """stem from baseline to C, Cyrillic D-bowl."""
        stem = rect(stem_x, 0, stem_x + sw, C)
        return uni(stem, make_bowl(stem_x, x_right, bowl_top)), adv

    def g_lower_with_bowl(x0, x_right, adv):
        stem = rect(x0, 0, x0 + sw, X)
        return uni(stem, make_bowl(x0, x_right, BOWL_TOP_LOW)), adv

    def donor_geo(ch, is_lower):
        g = donor["glyf"][dcm[ord(ch)]]
        a = donor["hmtx"][dcm[ord(ch)]][0]
        sx = sl if is_lower else sf
        ysc = sy_low if is_lower else sy_cap
        ydy = dy_low if is_lower else dy_cap
        return (round(a * sx), round(g.xMin * sx), round(g.xMax * sx),
                round(g.yMin * ysc + ydy), round(g.yMax * ysc + ydy))

    def dco_cap(v):
        return round(v * sf * dxf_cap)

    def dco_low(v):
        return round(v * sl * dxf_low)

    def donor_leg_width(ch):
        g = donor["glyf"][dcm[ord(ch)]]
        coords, ends, flags = g.getCoordinates(donor["glyf"])
        xs = sorted(set(round(x) for x, y in coords if y < 0))
        if not xs:
            return 0
        span = xs[-1] - xs[0]
        th = max(20, span * 0.25)
        clusters = []
        cur = [xs[0]]
        for x in xs[1:]:
            if x - cur[-1] <= th:
                cur.append(x)
            else:
                clusters.append(cur)
                cur = [x]
        clusters.append(cur)
        c = clusters[0]
        return max(c) - min(c)

    def donor_bar_height(ch):
        g = donor["glyf"][dcm[ord(ch)]]
        coords, ends, flags = g.getCoordinates(donor["glyf"])
        start = 0
        best = None
        for end in ends:
            pts = coords[start:end + 1]
            start = end + 1
            ymn = min(p[1] for p in pts)
            if best is None or ymn > best:
                best = ymn
        return best

    LEGW_CAP = round(donor_leg_width("Д") * sf)
    LEGW_LOW = round(donor_leg_width("д") * sl)
    BAR_CAP = round((donor_bar_height("Д") - dH_min) * sy_cap)
    BAR_LOW = round((donor_bar_height("д") - dL_min) * sy_low)
    _ba, _bx0, _bx1, _, _ = donor_geo("Б", False)
    BOWL_W_CAP = _bx1 - (_bx0 + sw - 2)
    _la, _lx0, _lx1, _, _ = donor_geo("ь", True)
    BOWL_W_LOW = _lx1 - (_lx0 + sw - 2)
    GAP_MIN = round(sw * 0.52)

    def widen_two(x0, r_edge, adv):
        need = 2 * sw + GAP_MIN
        if r_edge - x0 < need:
            d = need - (r_edge - x0)
            return r_edge + d, adv + d
        return r_edge, adv

    def widen_three(x0, r_edge, adv):
        need = 3 * sw + 2 * GAP_MIN
        if r_edge - x0 < need:
            d = need - (r_edge - x0)
            return r_edge + d, adv + d
        return r_edge, adv

    # ---- built capitals --------------------------------------------------
    # Г
    a, x0, x1, _, _ = donor_geo("Г", False)
    add_path_glyph("uni0413", uni(rect(x0, 0, x0 + sw, C), rect(x0, C - hb, x1, C)), a)
    # П
    a, x0, x1, _, _ = donor_geo("П", False)
    x1, a = widen_two(x0, x1, a)
    add_path_glyph("uni041F", uni(rect(x0, 0, x0 + sw, C), rect(x1 - sw, 0, x1, C),
                                  rect(x0, C - hb, x1, C)), a)
    # Ш
    a, x0, x1, _, _ = donor_geo("Ш", False)
    x1, a = widen_three(x0, x1, a)
    xm = (x0 + x1) // 2
    add_path_glyph("uni0428", uni(rect(x0, 0, x0 + sw, C), rect(xm - sw // 2, 0, xm + sw // 2, C),
                                  rect(x1 - sw, 0, x1, C), rect(x0, 0, x1, hb)), a)
    # Щ: three stems, bottom bar overhangs right, tail hangs from the overhang
    a, _, x1, _, _ = donor_geo("Щ", False)
    x0 = dco_cap(83); rs = dco_cap(783); over = dco_cap(871); tl = dco_cap(798)
    rs_new, a = widen_three(x0, rs, a)
    over += rs_new - rs; rs = rs_new
    xm = (x0 + rs) // 2
    tw = LEGW_CAP
    add_path_glyph("uni0429", uni(rect(x0, 0, x0 + sw, C), rect(xm - sw // 2, 0, xm + sw // 2, C),
                                  rect(rs - sw, 0, rs, C), rect(x0, 0, over, hb),
                                  rect(over - tw, -dec, over, 0)), a)
    # Ц: two stems, bottom bar overhangs right, tail hangs from the overhang
    a, _, x1, _, _ = donor_geo("Ц", False)
    x0 = dco_cap(83); rs = dco_cap(542); over = dco_cap(630); tl = dco_cap(557)
    rs_new, a = widen_two(x0, rs, a)
    over += rs_new - rs; rs = rs_new
    tw = LEGW_CAP
    add_path_glyph("uni0426", uni(rect(x0, 0, x0 + sw, C), rect(rs - sw, 0, rs, C),
                                  rect(x0, 0, over, hb), rect(over - tw, -dec, over, 0)), a)
    # Ь
    a, x0, x1, _, _ = donor_geo("Ь", False)
    p, _ = with_bowl(x0, x0 + sw - 2 + BOWL_W_CAP, a, BOWL_TOP_CAP)
    add_path_glyph("uni042C", p, a)
    # Ъ
    a, x0, x1, _, _ = donor_geo("Ъ", False)
    stem_x = dco_cap(188)
    stem = rect(stem_x, 0, stem_x + sw, C)
    bowl = make_bowl(stem_x, stem_x + sw - 2 + BOWL_W_CAP, BOWL_TOP_CAP)
    topbar = rect(x0, C - hb, stem_x + sw, C)
    add_path_glyph("uni042A", uni(stem, bowl, topbar), a)
    # Ы
    a, x0, x1, _, _ = donor_geo("Ы", False)
    left, _ = with_bowl(x0, x0 + sw - 2 + BOWL_W_CAP, a, BOWL_TOP_CAP)
    right_stem = rect(x1 - sw, 0, x1, C)
    add_path_glyph("uni042B", uni(left, right_stem), a)
    # Б
    a, x0, x1, _, _ = donor_geo("Б", False)
    stem = rect(x0, 0, x0 + sw, C)
    bowl = make_bowl(x0, x1, BOWL_TOP_CAP)
    bar = rect(x0, C - hb, dco_cap(471), C)
    add_path_glyph("uni0411", uni(stem, bowl, bar), a)
    # Э = mirrored C + middle bar
    a, x0, x1, y0, y1 = donor_geo("Э", False)
    cb = bbox_of(C_path); mC = fit_bbox(mirror(C_path, (cb[0] + cb[2]) / 2), x0, y0, x1, y1)
    mC.reverse()  # match rect() winding before the union
    byc = round(353 * sy)
    bar = rect(round(x0 + (x1 - x0) * 0.32), byc - BAR_CAP // 2, x1 - round(0.30 * sw), byc - BAR_CAP // 2 + BAR_CAP)
    p_ed = uni(mC, bar)
    add_path_glyph("uni042D", p_ed, a)
    # Ю
    a, x0, x1, y0, y1 = donor_geo("Ю", False)
    stem = rect(x0, 0, x0 + sw, C)
    byc = round(353 * sy)
    bar = rect(x0 + sw, byc - BAR_CAP // 2, dco_cap(309), byc - BAR_CAP // 2 + BAR_CAP)
    oo = fit_bbox(O_path, dco_cap(309), y0, x1, y1)
    add_path_glyph("uni042E", uni(stem, bar, oo), a)
    # Ж = K + mirrored K sharing the stem
    a, x0, x1, _, _ = donor_geo("Ж", False)
    Kx = bbox_of(K_path)
    kx0 = Kx[0]
    stem_c = kx0 + sw / 2
    mK = mirror(K_path, stem_c)
    zh = uni(K_path, mK)
    zh = fit_bbox(zh, x0, 0, x1, C)
    add_path_glyph("uni0416", zh, a)

    # ж: Barlow k without the ascender, plus its mirror, sharing the stem
    a, x0, x1, y0, y1 = donor_geo("ж", True)
    k_full = bpath(bcm[ord("k")])
    k_crop = diff(k_full, rect(-500, X + 1, 2000, 2000))
    ksx0 = bbox_of(k_full)[0]
    zh_low = uni(k_crop, mirror(k_crop, ksx0 + sw / 2))
    zh_low = fit_bbox(zh_low, x0, y0, x1, y1)
    add_path_glyph("uni0436", zh_low, a)

    # к: Barlow k without the ascender, straight strokes as in Barlow
    k_adv = hmtx[bcm[ord("k")]][0]
    add_path_glyph("uni043A", k_crop, k_adv)

    # ---- И, Й, Я ---------------------------------------------------------
    n_adv = hmtx[bcm[ord("N")]][0]
    N_path = bpath(bcm[ord("N")])
    a_i, ix0, ix1, _, _ = donor_geo("И", False)
    ig = fit_bbox(mirror(N_path, n_adv / 2), ix0, 0, ix1, C)
    add_path_glyph("uni0418", ig, a_i)
    # breve from donor
    d_ig = dcm[0x0419]
    breve_draw = None
    bg = None
    for comp in donor["glyf"][d_ig].components:
        if "breve" in comp.glyphName:
            gname_b = comp.glyphName
            breve_draw = donor.getGlyphSet()[gname_b].draw
            bg = donor["glyf"][gname_b]
            break
    if breve_draw is None:
        raise SystemExit("breve not found")
    rec = DecomposingRecordingPen(dglyphset)
    breve_draw(rec)
    breve = pathops.Path()
    rec.replay(TransformPen(breve.getPen(), (sl, 0, 0, sy, 0, 0)))
    bb = bbox_of(breve)
    breve0 = breve
    breve = xf(breve, (1, 0, 0, 1, (ix0 + ix1) / 2 - (bb[0] + bb[2]) / 2, 0))
    add_path_glyph("uni0419", uni(ig, breve), a_i)
    # Я = mirrored R
    R_path = bpath(bcm[ord("R")])
    r_adv = hmtx[bcm[ord("R")]][0]
    a_ya, yx0, yx1, _, _ = donor_geo("Я", False)
    ya = fit_bbox(mirror(R_path, r_adv / 2), yx0, 0, yx1, C)
    add_path_glyph("uni042F", ya, a_ya)

    # ---- built lowercase -------------------------------------------------
    # г
    a, x0, x1, _, _ = donor_geo("г", True)
    add_path_glyph("uni0433", uni(rect(x0, 0, x0 + sw, X), rect(x0, X - hb, x1, X)), a)
    # п
    a, x0, x1, _, _ = donor_geo("п", True)
    x1, a = widen_two(x0, x1, a)
    add_path_glyph("uni043F", uni(rect(x0, 0, x0 + sw, X), rect(x1 - sw, 0, x1, X),
                                  rect(x0, X - hb, x1, X)), a)
    # ш
    a, x0, x1, _, _ = donor_geo("ш", True)
    x1, a = widen_three(x0, x1, a)
    xm = (x0 + x1) // 2
    add_path_glyph("uni0448", uni(rect(x0, 0, x0 + sw, X), rect(xm - sw // 2, 0, xm + sw // 2, X),
                                  rect(x1 - sw, 0, x1, X), rect(x0, 0, x1, hb)), a)
    # ц: two stems, bottom bar overhangs right, tail hangs from the overhang
    a, x0, _, _, _ = donor_geo("ц", True)
    rs = dco_low(442); over = dco_low(520); tl = dco_low(449)
    rs_new, a = widen_two(x0, rs, a)
    over += rs_new - rs; rs = rs_new
    tw = LEGW_LOW
    add_path_glyph("uni0446", uni(rect(x0, 0, x0 + sw, X), rect(rs - sw, 0, rs, X),
                                  rect(x0, 0, over, hb), rect(over - tw, -desc_l, over, 0)), a)
    # щ
    a, x0, _, _, _ = donor_geo("щ", True)
    rs = dco_low(644); over = dco_low(722); tl = dco_low(651)
    rs_new, a = widen_three(x0, rs, a)
    over += rs_new - rs; rs = rs_new
    xm = (x0 + rs) // 2
    tw = LEGW_LOW
    add_path_glyph("uni0449", uni(rect(x0, 0, x0 + sw, X), rect(xm - sw // 2, 0, xm + sw // 2, X),
                                  rect(rs - sw, 0, rs, X), rect(x0, 0, over, hb),
                                  rect(over - tw, -desc_l, over, 0)), a)
    # ь — Barlow b bowl at the Cyrillic bowl height, stem to x-height
    a, x0, x1, _, _ = donor_geo("ь", True)
    stem = rect(x0, 0, x0 + sw, X)
    add_path_glyph("uni044C", uni(stem, make_bowl(x0, x0 + sw - 2 + BOWL_W_LOW, BOWL_TOP_LOW)), a)
    # ъ
    a, x0, x1, _, _ = donor_geo("ъ", True)
    stem_x = dco_low(152)
    stem = rect(stem_x, 0, stem_x + sw, X)
    bowl = make_bowl(stem_x, stem_x + sw - 2 + BOWL_W_LOW, BOWL_TOP_LOW)
    topbar = rect(x0, X - hb, stem_x + sw, X)
    add_path_glyph("uni044A", uni(stem, bowl, topbar), a)
    # ы
    a, x0, x1, _, _ = donor_geo("ы", True)
    left, _ = g_lower_with_bowl(x0, x0 + sw - 2 + BOWL_W_LOW, a)
    right_stem = rect(x1 - sw, 0, x1, X)
    add_path_glyph("uni044B", uni(left, right_stem), a)
    # э
    a, x0, x1, y0, y1 = donor_geo("э", True)
    cb2 = bbox_of(c_path); mc = fit_bbox(mirror(c_path, (cb2[0] + cb2[2]) / 2), x0, y0, x1, y1)
    mc.reverse()  # match rect() winding before the union
    byc = round(260 * sy)
    bar = rect(round(x0 + (x1 - x0) * 0.32), byc - BAR_LOW // 2, x1 - round(0.30 * sw), byc - BAR_LOW // 2 + BAR_LOW)
    p_ed_l = uni(mc, bar)
    add_path_glyph("uni044D", p_ed_l, a)
    # ю
    a, x0, x1, y0, y1 = donor_geo("ю", True)
    stem = rect(x0, 0, x0 + sw, X)
    byc = round(265 * sy)
    bar = rect(x0 + sw, byc - BAR_LOW // 2, dco_low(255), byc - BAR_LOW // 2 + BAR_LOW)
    oo = fit_bbox(o_path, dco_low(255), y0, x1, y1)
    add_path_glyph("uni044E", uni(stem, bar, oo), a)

    # ф: two Cyrillic D-bowls on the stem, flat joins like Ф
    a, x0, x1, y0, y1 = donor_geo("ф", True)
    fcx = (x0 + x1) // 2
    stem_x0 = fcx - sw // 2
    stem_x1 = stem_x0 + sw
    fy_bot = round(-12 * sy)
    fy_top = round(527 * sy)
    stem = rect(stem_x0, round(-200 * sy), stem_x1, round(710 * sy))
    rb = d_bowl(stem_x1 - 2, fy_bot, x1, fy_top, hb, hb, sw, stem_x1)
    wl = (stem_x0 + 2) - x0
    lb = mirror(d_bowl(0, fy_bot, wl, fy_top, hb, hb, sw, 0), wl / 2)
    lb = xf(lb, (1, 0, 0, 1, x0, 0))
    add_path_glyph("uni0444", uni(stem, rb, lb), a)

    # ---- extended Cyrillic ----------------------------------------------
    # Є / є = mirrored Э / э
    a, x0, x1, y0, y1 = donor_geo("Є", False)
    q = mirror(p_ed, (bbox_of(p_ed)[0] + bbox_of(p_ed)[2]) / 2)
    add_path_glyph("uni0404", fit_bbox(q, x0, y0, x1, y1), a)
    a, x0, x1, y0, y1 = donor_geo("є", True)
    q = mirror(p_ed_l, (bbox_of(p_ed_l)[0] + bbox_of(p_ed_l)[2]) / 2)
    add_path_glyph("uni0454", fit_bbox(q, x0, y0, x1, y1), a)

    # Ў / ў = Y / y + Plex breve
    Y_path = bpath(bcm[ord("Y")])
    y_path = bpath(bcm[ord("y")])
    a, _, _, _, _ = donor_geo("Ў", False)
    yb = bbox_of(Y_path)
    dY = xf(breve0, (1, 0, 0, 1, (yb[0] + yb[2]) / 2 - (bbox_of(breve0)[0] + bbox_of(breve0)[2]) / 2, 0))
    add_path_glyph("uni040E", uni(Y_path, dY), a)
    a, _, _, _, _ = donor_geo("ў", True)
    yb = bbox_of(y_path)
    dy = round((donor["glyf"][dcm[0x045E]].yMax - donor["glyf"][dcm[0x0419]].yMax) * sy_low)
    dY2 = xf(breve0, (1, 0, 0, 1, (yb[0] + yb[2]) / 2 - (bbox_of(breve0)[0] + bbox_of(breve0)[2]) / 2, dy))
    add_path_glyph("uni045E", uni(y_path, dY2), a)

    # Ґ / ґ = Г / г with the upturn on the right end of the top bar
    a, _, _, _, _ = donor_geo("Ґ", False)
    gx0 = dco_cap(83); gx1 = dco_cap(436); gbr = dco_cap(363)
    p = uni(rect(gx0, 0, gx0 + sw, C), rect(gx0, C - hb, gbr, C),
            rect(gbr, C - hb, gx1, round(C + 148 * sy_cap)))
    add_path_glyph("uni0490", p, a)
    a, _, _, _, _ = donor_geo("ґ", True)
    lx0 = dco_low(76); lx1 = dco_low(371); lbr = dco_low(300)
    p = uni(rect(lx0, 0, lx0 + sw, X), rect(lx0, X - hb, lbr, X),
            rect(lbr, X - hb, lx1, round(X + 140 * sy_low)))
    add_path_glyph("uni0491", p, a)

    # acute helper (Barlow acute fitted to the donor accent box, centred over the base)
    acute = bpath(bcm[0xB4])

    def donor_accent_box(ch, sx):
        g = donor["glyf"][dcm[ord(ch)]]
        coords, ends, flags = g.getCoordinates(donor["glyf"])
        low = ch.islower()
        ysc = sy_low if low else sy_cap
        ydy = dy_low if low else dy_cap
        start = 0
        best = None
        for end in ends:
            pts = coords[start:end + 1]
            start = end + 1
            xs = [p[0] * sx for p in pts]; ys = [p[1] * ysc + ydy for p in pts]
            box = (min(xs), min(ys), max(xs), max(ys))
            if best is None or box[3] > best[3]:
                best = box
        return best

    def acute_over(base, ch, sx):
        bb = bbox_of(base)
        xa0, ya0, xa1, ya1 = donor_accent_box(ch, sx)
        w = xa1 - xa0; h = ya1 - ya0
        cx = (bb[0] + bb[2]) / 2
        return fit_bbox(acute, cx - w / 2, ya0, cx + w / 2, ya1)

    # Ѓ / ѓ = Г / г + acute
    a, x0, x1, _, _ = donor_geo("Г", False)
    base_ge = uni(rect(x0, 0, x0 + sw, C), rect(x0, C - hb, x1, C))
    a_f, _, _, _, _ = donor_geo("Ѓ", False)
    add_path_glyph("uni0403", uni(base_ge, acute_over(base_ge, "Ѓ", sf)), a_f)
    a, x0, x1, _, _ = donor_geo("г", True)
    base_ge_l = uni(rect(x0, 0, x0 + sw, X), rect(x0, X - hb, x1, X))
    a_f, _, _, _, _ = donor_geo("ѓ", True)
    add_path_glyph("uni0453", uni(base_ge_l, acute_over(base_ge_l, "ѓ", sl)), a_f)
    # Ќ / ќ = К / к + acute
    a_f, _, _, _, _ = donor_geo("Ќ", False)
    add_path_glyph("uni040C", uni(K_path, acute_over(K_path, "Ќ", sf)), a_f)
    a_f, _, _, _, _ = donor_geo("ќ", True)
    add_path_glyph("uni045C", uni(k_crop, acute_over(k_crop, "ќ", sl)), k_adv)

    # Љ / љ = Л / л + D-bowl on the right stem
    a, _, _, _, _ = donor_geo("Љ", False)
    base = dpath(dcm[ord("Л")], sf, sy_cap, dy_cap)
    rb = bbox_of(base)[2]
    add_path_glyph("uni0409", uni(base, make_bowl(rb - sw, rb - 2 + BOWL_W_CAP, BOWL_TOP_CAP)), a)
    a, _, _, _, _ = donor_geo("љ", True)
    base = dpath(dcm[ord("л")], sl, sy_low, dy_low)
    rb = bbox_of(base)[2]
    add_path_glyph("uni0459", uni(base, make_bowl(rb - sw, rb - 2 + BOWL_W_LOW, BOWL_TOP_LOW)), a)

    # Њ / њ = Н / н + D-bowl on the right stem
    a, _, _, _, _ = donor_geo("Њ", False)
    base = bpath(bcm[ord("H")])
    rb = bbox_of(base)[2]
    add_path_glyph("uni040A", uni(base, make_bowl(rb - sw, rb - 2 + BOWL_W_CAP, BOWL_TOP_CAP)), a)
    a, _, _, _, _ = donor_geo("њ", True)
    base = dpath(dcm[ord("н")], sl, sy_low, dy_low)
    rb = bbox_of(base)[2]
    add_path_glyph("uni045A", uni(base, make_bowl(rb - sw, rb - 2 + BOWL_W_LOW, BOWL_TOP_LOW)), a)

    # Џ / џ = two stems, bottom bar, centred descender like Д/Ц
    a, x0, x1, _, _ = donor_geo("Џ", False)
    xm = (x0 + x1) // 2
    add_path_glyph("uni040F", uni(rect(x0, 0, x0 + sw, C), rect(x1 - sw, 0, x1, C),
                                  rect(x0, 0, x1, hb),
                                  rect(xm - LEGW_CAP // 2, -dec, xm - LEGW_CAP // 2 + LEGW_CAP, 0)), a)
    a, x0, x1, _, _ = donor_geo("џ", True)
    xm = (x0 + x1) // 2
    add_path_glyph("uni045F", uni(rect(x0, 0, x0 + sw, X), rect(x1 - sw, 0, x1, X),
                                  rect(x0, 0, x1, hb),
                                  rect(xm - LEGW_LOW // 2, -desc_l, xm - LEGW_LOW // 2 + LEGW_LOW, 0)), a)

    # ---- remaining Cyrillic from donor ----------------------------------
    for cp in sorted(dcm):
        if not in_ranges(cp) or cp in DIRECT or cp in DIRECT_CP or cp in DIRECT_CHAR or cp in BUILT or cp in bcm:
            continue
        dname = dcm[cp]
        gname = f"uni{cp:04X}"
        if gname in gorder:
            continue
        is_lower = 0x0430 <= cp <= 0x044F or cp == 0x0451
        sx = sl if is_lower else sf
        p = dpath(dname, sx, sy_low if is_lower else sy_cap, dy_low if is_lower else dy_cap)
        pen = TTGlyphPen(None)
        p.draw(pen)
        glyph = pen.glyph()
        glyph.recalcBounds(fglyf)
        fglyf[gname] = glyph
        adv = round(donor["hmtx"][dname][0] * sx)
        hmtx[gname] = (adv, glyph.xMin)
        gorder.append(gname)
        added.append(gname)
        for t in font["cmap"].tables:
            if t.isUnicode():
                t.cmap[cp] = gname

    font.setGlyphOrder(gorder)
    fglyf.glyphOrder = gorder
    font["maxp"].numGlyphs = len(gorder)
    font["hhea"].numberOfHMetrics = len(hmtx.metrics)

    family = "Barlow Semi Condensed Cyrillic"
    set_name(font, 1, family)
    set_name(font, 2, style)
    set_name(font, 4, f"{family} {style}")
    set_name(font, 6, f"BarlowSemiCondensedCyrillic-{style}")
    set_name(font, 16, family)
    set_name(font, 17, style)
    set_name(font, 10,
             "Pilot v3. Cyrillic built from Barlow Latin parts (stems, bars, bowls, mirrored N/R/K, digit 3) "
             "and from IBM Plex Sans Condensed (SIL OFL 1.1) for the remaining letters, scaled to the "
             "Barlow metric and stem. Both fonts SIL OFL 1.1.")

    kpairs = add_cyr_kern(font, gorder)
    font.save(out_path)
    print("saved", out_path, "added", len(added), "kern", kpairs)
    w2 = TTFont(out_path)
    w2.flavor = "woff2"
    w2.save(out_path.replace(".ttf", ".woff2"))


if __name__ == "__main__":
    main()
