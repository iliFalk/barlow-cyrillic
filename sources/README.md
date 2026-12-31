# Sources

`sources/ufo/*.ufoz` — 54 UFO3 packages (one per release TTF style: 3 widths × 9 weights × upright/italic), zipped in the standard `.ufoz` layout. Each contains outlines, advance widths, Unicode mappings, font info and glyph order, generated from the release TTFs with `tools/ttf_to_ufo.py` (fontTools ufoLib). They are outline sources, not design/interpolation masters; kerning stays in GPOS of the fonts and features are empty. No Glyphs source, EOT or variable GX build is included.
