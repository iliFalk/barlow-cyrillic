"""Convert the 54 release TTFs to standard .ufoz UFO3 sources."""
import glob, pathlib, shutil, tempfile, zipfile, types, sys
from fontTools.ttLib import TTFont
from fontTools.ufoLib import UFOWriter
from fontTools.pens.pointPen import SegmentToPointPen
from fontTools.pens.recordingPen import DecomposingRecordingPen

REPO = pathlib.Path("/home/ilja/work/barlow-cyrillic")
OUT = REPO / "sources/ufo"


def convert(ttf_path, ufo_dir):
    if ufo_dir.exists():
        shutil.rmtree(ufo_dir)
    font = TTFont(ttf_path)
    name = font["name"]
    family = name.getDebugName(1)
    style = name.getDebugName(2)
    ps_name = name.getDebugName(6)
    if style == "Regular":
        map_style = "regular"
    elif style == "Italic":
        map_style = "italic"
    elif "Bold" in style and "Italic" in style:
        map_style = "bold italic"
    elif "Bold" in style:
        map_style = "bold"
    elif "Italic" in style:
        map_style = "italic"
    else:
        map_style = "regular"
    writer = UFOWriter(str(ufo_dir), formatVersion=3)
    info = {
        "familyName": family, "styleName": style,
        "styleMapFamilyName": family, "styleMapStyleName": map_style,
        "unitsPerEm": font["head"].unitsPerEm,
        "ascender": font["hhea"].ascent, "descender": font["hhea"].descent,
        "xHeight": font["OS/2"].sxHeight, "capHeight": font["OS/2"].sCapHeight,
        "italicAngle": font["post"].italicAngle,
        "postscriptFontName": ps_name,
        "postscriptFullName": name.getDebugName(4) or ps_name,
        "versionMajor": 1, "versionMinor": 0,
        "openTypeOS2WeightClass": font["OS/2"].usWeightClass,
        "openTypeOS2WidthClass": font["OS/2"].usWidthClass,
    }
    c = name.getDebugName(0)
    if c:
        info["copyright"] = c
    writer.writeInfo(types.SimpleNamespace(**info))
    order = list(font.getGlyphOrder())
    writer.writeLib({"public.glyphOrder": order})
    gs = writer.getGlyphSet()
    cmap = font.getBestCmap()
    rev = {}
    for cp, gn in cmap.items():
        rev.setdefault(gn, []).append(cp)
    glyph_set = font.getGlyphSet()
    hmtx = font["hmtx"]
    for gn in order:
        rec = DecomposingRecordingPen(glyph_set)
        glyph_set[gn].draw(rec)
        go = types.SimpleNamespace(width=hmtx[gn][0], unicodes=rev.get(gn, []))

        def draw_points(pointPen, rec=rec):
            rec.replay(SegmentToPointPen(pointPen))

        gs.writeGlyph(gn, go, draw_points, validate=False)
    gs.writeContents()
    writer.writeGroups({})
    writer.writeKerning({})
    writer.writeFeatures("")
    writer.writeLayerContents()
    writer.close()
    return len(order)


def zip_ufo(ufo_dir, ufoz_path):
    with zipfile.ZipFile(ufoz_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in ufo_dir.rglob("*"):
            if p.is_file():
                z.write(p, p.relative_to(ufo_dir.parent))


if __name__ == "__main__":
    files = sorted(glob.glob(str(REPO / "fonts/ttf/*.ttf")))
    if len(sys.argv) > 1:
        files = [f for f in files if sys.argv[1] in f]
    OUT.mkdir(parents=True, exist_ok=True)
    for f in files:
        stem = pathlib.Path(f).stem
        tmp_root = pathlib.Path(tempfile.mkdtemp(prefix="ufo_", dir="/tmp"))
        ufo_dir = tmp_root / f"{stem}.ufo"
        try:
            n = convert(f, ufo_dir)
            zip_ufo(ufo_dir, OUT / f"{stem}.ufoz")
            print("ufoz", stem, n)
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)
