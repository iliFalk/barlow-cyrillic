# Barlow Semi Condensed Cyrillic

Cyrillic extension of Barlow Semi Condensed in TTF, OTF, WOFF and WOFF2.

- **What it does:** Adds a Cyrillic set to Barlow in three widths (Barlow, Semi Condensed, Condensed) at all nine weights, 100–900, upright and italic.
- **What it is:** A derivative font family under SIL OFL 1.1, with the build scripts and specimens.
- **What it needs:** The parent Barlow Semi Condensed and IBM Plex Sans Condensed binaries for a rebuild.
- **How to start:** open `specimen-text.html` in a browser, or install `fonts/ttf/BarlowSemiCondensedCyrillic-Regular.ttf`.

```
open specimen-text.html
```

## Contents

- `fonts/ttf/`, `fonts/otf/`, `fonts/woff/`, `fonts/woff2/` — `BarlowCyrillic-*`, `BarlowSemiCondensedCyrillic-*`, `BarlowCondensedCyrillic-*`; styles Thin–Black and `Italic`/`ThinItalic`–`BlackItalic` (54 styles × 4 formats).
- `tools/build_cyrillic.py` — the builder (Python, fontTools + skia-pathops, Python 3.14 venv); `tools/make_synth_plex.py` — Plex 800/900 donor synthesis; `tools/build_italic.py` — italic family from Barlow Italic; `tools/build_release.py` — formats, naming, autohinting; `tools/ttf_to_ufo.py` — UFO3 export.
- `specimen.html`, `specimen-text.html`, `specimen-extended.html`, `specimen-kerning.html`, `specimen-weights.html`, `specimen-italic.html`, `specimen-widths.html` — specimens.
- `sources/ufo/*.ufoz` — 54 UFO3 sources (one per style), zipped; `sources/README.md` notes scope.
- `OFL.txt` (Barlow), `OFL-IBM-Plex-Sans-Condensed.txt` — parent licences.

## How the Cyrillic is built

- **Barlow's own glyphs, shared by cmap:** А В Е К М Н О Р С Т У Х · а е о р с у х · Ё ё (from Ë ë) · З (from digit 3) · І і (I i) · Ј ј (J j) · Ѕ ѕ (S s) · Ї ї (Ï ï).
- **Built from Barlow outlines:** И = mirrored N · Й = И + Plex breve · Я = mirrored R ·
  Ж = K + mirrored K sharing the stem · ж = k (ascender cropped) + its mirror. И, Й, Я keep the donor sidebearings (fitted to the donor bbox, not to the full advance).
- **Assembled from Barlow stems (H), bars (T) and Cyrillic D-bowls:** Г П Ш Щ Ц Ь Ъ Ы Б Э Ю · г п ш щ ц ь ъ ы э ю ф. Bowls are D-shaped at the Cyrillic bowl heights, walls hb/sw, one width per case (from Б/ь). Ц Щ ц щ carry a right-edge descender below the overhanging bar; its depth equals the donor leg of Д/д. ф has two bowls; Э/Ю bars use the Д/д bar thickness.
- **Extended Cyrillic (be, uk, sr, mk):** Є є = mirrored Э/э · Ў ў = Y/y + Plex breve ·
  Ґ ґ = Г/г with the upturn · Ѓ ѓ, Ќ ќ = Г/г, К and Barlow k (ascender cropped) + acute ·
  Љ љ, Њ њ = Л/л, Н/н + D-bowl · Џ џ = two stems + bottom bar + centred descender ·
  к = Barlow k without the ascender.
- **Widths:** Normal uses IBM Plex Sans donors and Barlow; Condensed uses IBM Plex Sans Condensed donors and Barlow Condensed; Semi Condensed stays on the original pipeline. All three keep the same stem and bar (`sw`, `hb`) per weight; glyph proportions scale with the width master.
- **Weight normalisation:** donor lowercase scales to Barlow x-height and donor caps to cap height with the baseline pinned; the donor stroke is thickened to the Barlow stem `sw` of the weight; multi-stem letters (П Ш Щ Ц) keep an inner gap of at least 0.52 sw; the ы/ь/ъ bowl keeps a 65-unit counter.
- **Italic:** the Latin and shared glyphs come from Barlow Semi Condensed Italic; all new Cyrillic glyphs are sheared 7° (the Barlow italic angle), advances and sidebearings follow a Latin reference glyph, italic kerning comes from the parent Italic GPOS.
- **Hinting:** every release TTF is processed by `ttfautohint -n` with defaults, the same pipeline as the parent; all new upright and italic glyphs carry instructions.
- **IBM Plex Sans Condensed outlines, scaled to the Barlow metric and stem:**
  Д Л Ф Ч · б в д з и й л м н т ч я · Ђ ђ Ћ ћ.

## Metrics used per weight

| Weight | sw (stem) | hb (bar) | x-scale lowercase | x-scale caps | y-scale caps | y-scale lowercase |
|---|---|---|---|---|---|---|
| 100 Thin | 30 | 28 | 0.9286 | 0.8849 | 1.0029 | 0.9826 |
| 200 ExtraLight | 39 | 35 | 0.9268 | 0.8813 | 1.0029 | 0.9884 |
| 300 Light | 53 | 47 | 0.9250 | 0.8767 | 1.0029 | 0.9961 |
| 400 Regular | 71 | 62 | 0.9507 | 0.9118 | 1.0029 | 0.9961 |
| 500 Medium | 96 | 84 | 0.9438 | 0.9025 | 1.0029 | 0.9942 |
| 600 SemiBold | 116 | 101 | 0.9412 | 0.8974 | 1.0029 | 0.9905 |
| 700 Bold | 141 | 122 | 0.9439 | 0.8958 | 1.0029 | 0.9757 |
| 800 ExtraBold | 166 | 143 | 0.9569 | 0.8960 | 1.0029 | 0.9392 |
| 900 Black | 188 | 161 | 0.9761 | 0.9118 | 1.0029 | 0.9103 |

Cap height 700; the table lists the Semi Condensed master; Normal and Condensed share `sw`/`hb` and scale widths ≈1.12× / 0.80×.

## Use

Load the files from `fonts/woff2/` (upright and italic are separate families per file) or install the TTFs from `fonts/ttf/`.

The family is renamed; Barlow's OFL has no Reserved Font Name. Derivative licence: SIL OFL 1.1.

## Known limits of 1.0

- Semi Condensed width only; Barlow also ships normal and Condensed widths.
- Cyrillic kerning: a new PairPos lookup adds Cyrillic pairs derived from the parent's Latin kern by side profiles; shared Latin pairs keep parent values (upright 1235–1287 pairs; italic 539–638).
- 21 letters are Plex outlines (list above): width, weight and height match, drawing does not. At 800/900 the Plex part is Bold thickened by 30/55 units; 100–300 use native Plex Thin/ExtraLight/Light.
- Sources are generated UFO3 `.ufoz` files, not master sources; no Glyphs source, EOT or variable GX build.
