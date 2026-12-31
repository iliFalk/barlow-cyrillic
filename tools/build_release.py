"""Build the 1.0 release package: fixed metadata, TTF, OTF (CFF), WOFF, WOFF2."""
import shutil, sys, subprocess
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

SRC = Path("/home/ilja/.hermes/cache/scratch/barlow-cyr-pilot/out_weights")
SRC_IT = Path("/home/ilja/.hermes/cache/scratch/barlow-cyr-pilot/out_italic")
DST = Path("/home/ilja/work/barlow-cyrillic")
VERSION = "1.000"

WEIGHTS = [("Thin", "Thin", 100), ("ExtraLight", "ExtraLight", 200), ("Light", "Light", 300),
           ("Regular", "Regular", 400), ("Medium", "Medium", 500), ("SemiBold", "SemiBold", 600),
           ("Bold", "Bold", 700), ("ExtraBold", "ExtraBold", 800), ("Black", "Black", 900)]
ITALICS = [("Italic", "Italic"), ("ThinItalic", "Thin Italic"), ("ExtraLightItalic", "ExtraLight Italic"),
           ("LightItalic", "Light Italic"), ("MediumItalic", "Medium Italic"), ("SemiBoldItalic", "SemiBold Italic"),
           ("BoldItalic", "Bold Italic"), ("ExtraBoldItalic", "ExtraBold Italic"), ("BlackItalic", "Black Italic")]


def set_names(font, style, name_style=None, ps_style=None):
    name = font["name"]
    family = "Barlow Semi Condensed Cyrillic"
    name_style = name_style or style
    ps_style = ps_style or style
    full = f"{family} {name_style}"
    ps = f"BarlowSemiCondensedCyrillic-{ps_style}"
    values = {
        1: family, 2: name_style, 3: f"{VERSION};TRBY;{ps}", 4: full,
        5: f"Version {VERSION}", 6: ps, 16: family, 17: name_style,
    }
    # keep copyright (0), designer, license, vendor from the parent
    for name_id, val in values.items():
        # remove all languages/platforms for the ids we set, then write both MS and Mac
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
        "FullName": full_name,
        "FamilyName": family,
        "Weight": src["name"].getDebugName(2) or "Regular",
        "version": VERSION,
        "Notice": copyright_,
        "Copyright": copyright_,
    }
    fb.setupCFF(ps_name, font_info, charstrings, {"BlueValues": []})
    fb.setupHorizontalMetrics({gn: (hmtx[gn][0], hmtx[gn][1]) for gn in glyph_order})
    fb.setupHorizontalHeader(ascent=src["hhea"].ascent, descent=src["hhea"].descent,
                             lineGap=src["hhea"].lineGap)

    # reuse the parent tables verbatim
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

    jobs = [(style, style, None) for style, _, _ in WEIGHTS] + [(it, ns, SRC_IT) for it, ns in ITALICS]
    for style, name_style, src_dir in jobs:
        src_path = (src_dir or SRC) / f"BarlowSemiCondensedCyrillic-{style}.ttf"
        f = TTFont(src_path)
        set_names(f, style, name_style=name_style, ps_style=style)
        stem = f"BarlowSemiCondensedCyrillic-{style}"
        ttf_out = DST / "fonts/ttf" / f"{stem}.ttf"
        f.save(ttf_out)
        # autohint every release TTF (matches the parent Barlow hinting pipeline)
        hint_tmp = ttf_out.with_suffix(".hint.ttf")
        subprocess.run([sys.executable, "-m", "ttfautohint", "-n", str(ttf_out), str(hint_tmp)], check=True)
        hint_tmp.replace(ttf_out)

        # WOFF and WOFF2 from the release TTF
        wf = TTFont(ttf_out)
        wf.flavor = "woff"
        wf.save(DST / "fonts/woff" / f"{stem}.woff")
        w2 = TTFont(ttf_out)
        w2.flavor = "woff2"
        w2.save(DST / "fonts/woff2" / f"{stem}.woff2")

        # OTF (CFF)
        build_cff_otf(ttf_out, DST / "fonts/otf" / f"{stem}.otf")
        print("built", stem)

    print("done")


if __name__ == "__main__":
    main()
