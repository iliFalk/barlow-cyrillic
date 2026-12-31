import os, subprocess, sys, pathlib
ROOT = pathlib.Path(os.environ.get("BARLOW_CYR_WORK", pathlib.Path(__file__).resolve().parents[1] / "build"))
PY = os.environ.get("BARLOW_CYR_PY", sys.executable)
SCR = pathlib.Path(os.environ.get("BARLOW_CYR_SRC", ROOT))
styles = ["Thin","ExtraLight","Light","Regular","Medium","SemiBold","Bold","ExtraBold","Black"]
def semi_donor(style):
    if style in ("Thin","ExtraLight","Light"):
        return str(ROOT / f"IBMPlexSansCondensed-{style}.ttf")
    if style in ("Regular","Medium","SemiBold","Bold"):
        return f"{SCR}/IBMPlexSansCondensed-{style}.woff2"
    return str(ROOT / f"IBMPlexSansCondensed-{style}.ttf")
def norm_donor(style):
    return str(ROOT / f"IBMPlexSans-{style}.ttf")
def barlow_font(kind, style):
    pre = "Barlow" if kind == "normal" else "BarlowCondensed"
    if style == "Regular":
        return str(ROOT / f"{pre}-Regular.ttf")
    return str(ROOT / f"{pre}-{style}.ttf")
def barlow_italic_font(kind, style):
    pre = "Barlow" if kind == "normal" else "BarlowCondensed"
    if style == "Regular":
        return str(ROOT / f"{pre}-Italic.ttf")
    return str(ROOT / f"{pre}-{style}Italic.ttf")
def out_stem(kind, style, italic=False):
    if kind == "normal":
        base = "BarlowCyrillic"
    else:
        base = "BarlowCondensedCyrillic"
    suf = ("Italic" if style == "Regular" else f"{style}Italic") if italic else style
    return f"{base}-{suf}"
for d in ["out_widths/normal","out_widths/cond","out_italic_norm","out_italic_cond"]:
    (ROOT/d).mkdir(parents=True, exist_ok=True)
for style in styles:
    # normal upright
    cmd = [PY, str(ROOT/"build_ext.py"), barlow_font("normal",style), norm_donor(style),
           str(ROOT/f"out_widths/normal/{out_stem('normal',style)}.ttf"), style, semi_donor(style)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print("FAIL norm", style, r.stderr[-500:]); continue
    print("norm", style, r.stdout.strip().splitlines()[-1])
    # condensed upright
    cmd = [PY, str(ROOT/"build_ext.py"), barlow_font("cond",style), semi_donor(style),
           str(ROOT/f"out_widths/cond/{out_stem('cond',style)}.ttf"), style, semi_donor(style)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print("FAIL cond", style, r.stderr[-500:]); continue
    print("cond", style, r.stdout.strip().splitlines()[-1])
