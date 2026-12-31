import subprocess, pathlib
ROOT = pathlib.Path("/home/ilja/.hermes/cache/scratch/barlow-cyr-pilot")
PY = "/home/ilja/.hermes/cache/scratch/ftv/bin/python"
styles = ["Thin","ExtraLight","Light","Regular","Medium","SemiBold","Bold","ExtraBold","Black"]
def base_it(kind, style):
    pre = "Barlow" if kind == "normal" else "BarlowCondensed"
    return str(ROOT / (f"{pre}-Italic.ttf" if style == "Regular" else f"{pre}-{style}Italic.ttf"))
def up(kind, style):
    base = "BarlowCyrillic" if kind == "normal" else "BarlowCondensedCyrillic"
    d = "normal" if kind == "normal" else "cond"
    return str(ROOT / f"out_widths/{d}/{base}-{style}.ttf")
def out(kind, style):
    base = "BarlowCyrillic" if kind == "normal" else "BarlowCondensedCyrillic"
    d = "out_italic_norm" if kind == "normal" else "out_italic_cond"
    suf = "Italic" if style == "Regular" else f"{style}Italic"
    return str(ROOT / f"{d}/{base}-{suf}.ttf")
for kind in ("normal","cond"):
    for style in styles:
        r = subprocess.run([PY, str(ROOT/"build_italic.py"), up(kind,style), base_it(kind,style), out(kind,style), style], capture_output=True, text=True)
        if r.returncode:
            print("FAIL", kind, style, r.stderr[-400:])
        else:
            print("it", kind, style, "ok")
