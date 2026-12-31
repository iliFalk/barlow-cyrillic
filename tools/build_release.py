"""Build the release package: 3 widths, upright and italic, 9 weights; TTF (autohinted), OTF, WOFF, WOFF2."""
import shutil, sys, subprocess
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

ROOT = Path("/home/ilja/.hermes/cache/scratch/barlow-cyr-pilot")
DST = Path("/home/ilja/work/barlow-cyrillic")
VERSION = "1.000"

FAMILIES = [
    ("Barlow Cyrillic", "BarlowCyrillic", ROOT / "out_widths/normal", ROOT / "out_italic_norm"),
    ("Barlow Semi Condensed Cyrillic", "BarlowSemiCondensedCyrillic", ROOT / "out_weights", ROOT / "out_italic"),
    ("Barlow Condensed Cyrillic", "BarlowCondensedCyrillic", ROOT / "out_widths/cond", ROOT / "out_italic_cond"),
]
WEIGHTS = ["Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"]
ITALIC_SUFFIX = {"Regular": "Italic"}


def name_style(style, italic):
    if not italic:
        return style
    if style == "Regular":
        return "Italic"
    return f"{style} Italic"


def file_style(style, italic):
    if not italic:
        return style
    if style == "Regular":
        return "Italic"
    return f"{style}Italic"


def set_names(font, family, prefix, nstyle, fstyle):
    name = font["name"]
    full = f"{family} {nstyle}"
    ps = f"{prefix}-{fstyle}"
    values = {
        1: family, 2: nstyle, 3: f"{VERSION};TRBY;{ps}", 4: full,
        5: f"Version {VERSION}", 6: ps, 16: family, 17: nstyle,
    }
    for name_id, val in values.items():
        name.removeNames(nameID=name_id)
        name.setName(val, name_id, 3, 1, 0x409)
        name.setName(val, name_id, 1, 0, 0)
    font["head"].fontRevision = float(VERSION)


def build_cff_otf(ttf_path, out_path):
    src = TTFont(ttf_path)
    glyph_order = src.getGlyphOrder()
    glyph_set = src.getGlyphSet()
    hmtx = src["hmtx"]
    cmap = src.getBestCmap()
    fb = FontBuilder(src["head"].unitsPerEm, isTTF=False)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    charstrings = {}
    for gn in glyph_order:
        adv = hmtx[gn][0]
        t2pen = T2CharStringPen(adv, None, CFF2=False)
        q2c = Qu2CuPen(t2pen, max_err=1.0, all_cubic=False, reverse_direction=True)
        rec = DecomposingRecordingPen(glyph_set)
        glyph_set[gn].draw(rec)
        rec.replay(q2c)
        charstrings[gn] = t2pen.getCharString()
    ps_name = src["name"].getDebugName(6)
    copyright_ = src["name"].getDebugName(0) or ""
    full_name = src["name"].getDebugName(4) or ps_name
    family = src["name"].getDebugName(1) or ""
    font_info = {
        "FullName": full_name, "FamilyName": family,
        "Weight": src["name"].getDebugName(2) or "Regular",
        "version": VERSION, "Notice": copyright_, "Copyright": copyright_,
    }
    fb.setupCFF(ps_name, font_info, charstrings, {"BlueValues": []})
    fb.setupHorizontalMetrics({gn: (hmtx[gn][0], hmtx[gn][1]) for gn in glyph_order})
    fb.setupHorizontalHeader(ascent=src["hhea"].ascent, descent=src["hhea"].descent, lineGap=src["hhea"].lineGap)
    for tag in ("name", "OS/2", "cmap", "head", "hhea", "GDEF", "GPOS", "GSUB", "post"):
        fb.font[tag] = src[tag]
    fb.font["head"].fontRevision = float(VERSION)
    fb.save(out_path)


def main():
    for d in ("fonts/otf", "fonts/ttf", "fonts/woff", "fonts/woff2"):
        dpath = DST / d
        if dpath.exists():
            shutil.rmtree(dpath)
        dpath.mkdir(parents=True)
    total = 0
    for family, prefix, up_dir, it_dir in FAMILIES:
        for style in WEIGHTS:
            for italic in (False, True):
                src_dir = it_dir if italic else up_dir
                fs = file_style(style, italic)
                ns = name_style(style, italic)
                src_path = src_dir / f"{prefix}-{fs}.ttf"
                f = TTFont(src_path)
                set_names(f, family, prefix, ns, fs)
                stem = f"{prefix}-{fs}"
                ttf_out = DST / "fonts/ttf" / f"{stem}.ttf"
                f.save(ttf_out)
                hint_tmp = ttf_out.with_suffix(".hint.ttf")
                subprocess.run([sys.executable, "-m", "ttfautohint", "-n", str(ttf_out), str(hint_tmp)], check=True)
                hint_tmp.replace(ttf_out)
                wf = TTFont(ttf_out); wf.flavor = "woff"; wf.save(DST / "fonts/woff" / f"{stem}.woff")
                w2 = TTFont(ttf_out); w2.flavor = "woff2"; w2.save(DST / "fonts/woff2" / f"{stem}.woff2")
                build_cff_otf(ttf_out, DST / "fonts/otf" / f"{stem}.otf")
                total += 1
                print("built", stem)
    print("done", total)


if __name__ == "__main__":
    main()
