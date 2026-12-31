# Barlow Semi Condensed Cyrillic

Cyrillic extension of Barlow Semi Condensed in TTF, OTF, WOFF and WOFF2.

- **What it does:** Adds a Cyrillic set to Barlow Semi Condensed at weights 400, 500, 600 and 700.
- **What it is:** A derivative font family under SIL OFL 1.1, with the build script and two specimen pages.
- **What it needs:** The parent Barlow Semi Condensed and IBM Plex Sans Condensed binaries for a rebuild.
- **How to start:** open `specimen-text.html` in a browser, or install `fonts/ttf/BarlowSemiCondensedCyrillic-Regular.ttf`.

```
open specimen-text.html
```

## Contents

- `fonts/ttf/`, `fonts/otf/`, `fonts/woff/`, `fonts/woff2/` — `BarlowSemiCondensedCyrillic-{Regular,Medium,SemiBold,Bold}` in four formats (weights 400, 500, 600, 700).
- `tools/build_cyrillic.py` — the builder (Python, fontTools + skia-pathops, Python 3.14 venv).
- `specimen.html`, `specimen-text.html`, `specimen-extended.html`, `specimen-kerning.html` — specimens: three-block compare, Latin/Cyrillic pangram page, extended Cyrillic chart, kerning pairs with/without.
- `OFL.txt` (Barlow), `OFL-IBM-Plex-Sans-Condensed.txt` — parent licences.
- `AUTHORS.txt`, `DESCRIPTION.en_us.html` — attribution and one-paragraph description.

Version 1.000 (`name` table, `head.fontRevision`). Copyright and licence fields are retained from the parent.

## How the Cyrillic is built

- **Barlow's own glyphs, shared by cmap:** А В Е К М Н О Р С Т У Х · а е о р с у х · Ё ё (from Ë ë) · З (from digit 3) · І і (I i) · Ј ј (J j) · Ѕ ѕ (S s) · Ї ї (Ï ï).
- **Built from Barlow outlines:** И = mirrored N · Й = И + Plex breve · Я = mirrored R ·
  Ж = K + mirrored K sharing the stem · ж = k (ascender cropped) + its mirror. И, Й, Я keep the donor sidebearings (fitted to the donor bbox, not to the full advance).
- **Assembled from Barlow stems (H), bars (T) and Cyrillic D-bowls:**
  Г П Ш Щ Ц Ь Ъ Ы Б Э Ю · г п ш щ ц ь ъ ы э ю ф. The bowl of Б/Ь/Ъ/Ы and ь/ъ/ы is a
  D-shape (flat top/bottom, rounded right side; walls hb / sw) at the Cyrillic bowl heights
  (418 cap, 331 x-height), bottom flush with the baseline. Corner radii: outer rx = 0.53w × 1.24,
  ry = 0.27h × 1.24; inner radii = outer radius minus the stroke thickness (concentric corners). The bowl width is one value per case:
  all of Б/Ь/Ъ/Ы use the Б width, all of ь/ъ/ы the ь width. Ц, Щ, ц, щ carry a straight descender at the right edge below the overhanging bottom bar; its width and depth equal the donor leg of Д (д).
  ф has two D-bowls on its stem with flat joins, like Ф. The Э/Ю bars take the thickness of the Д (д) bar and merge into the bowl spine (the mirrored C and the bar have the same winding).
- **Extended Cyrillic (be, uk, sr, mk):** Є є = mirrored Э/э · Ў ў = Y/y + Plex breve ·
  Ґ ґ = Г/г with the upturn · Ѓ ѓ, Ќ ќ = Г/г, К and Barlow k (ascender cropped) + acute ·
  Љ љ, Њ њ = Л/л, Н/н + D-bowl · Џ џ = two stems + bottom bar + centred descender ·
  к = Barlow k without the ascender.
- **IBM Plex Sans Condensed outlines, scaled to the Barlow metric and stem:**
  Д Л Ф Ч · б в д з и й л м н т ч я · Ђ ђ Ћ ћ.

## Metrics used per weight

| Weight | sw (stem) | hb (bar) | x-scale lowercase | x-scale caps | y-scale |
|---|---|---|---|---|---|
| 400 Regular | 71 | 62 | 0.9507 | 0.9118 | 1.0029 |
| 500 Medium | 96 | 84 | 0.9438 | 0.9025 | 1.0029 |
| 600 SemiBold | 116 | 101 | 0.9412 | 0.8974 | 1.0029 |
| 700 Bold | 141 | 122 | 0.9439 | 0.8958 | 1.0029 |

Cap height 700, x-height from Barlow's `o` (514 / 517 / 519 / 522).

## Use

```css
@font-face { font-family: "Barlow Semi Condensed Cyrillic"; font-weight: 400; src: url("fonts/woff2/BarlowSemiCondensedCyrillic-Regular.woff2") format("woff2"); }
@font-face { font-family: "Barlow Semi Condensed Cyrillic"; font-weight: 500; src: url("fonts/woff2/BarlowSemiCondensedCyrillic-Medium.woff2") format("woff2"); }
@font-face { font-family: "Barlow Semi Condensed Cyrillic"; font-weight: 600; src: url("fonts/woff2/BarlowSemiCondensedCyrillic-SemiBold.woff2") format("woff2"); }
@font-face { font-family: "Barlow Semi Condensed Cyrillic"; font-weight: 700; src: url("fonts/woff2/BarlowSemiCondensedCyrillic-Bold.woff2") format("woff2"); }
```

The family is renamed (Barlow's OFL has no Reserved Font Name, so a derivative may keep the name,
but a distinct name avoids confusion). Licence of the derivative: SIL OFL 1.1.

## Known limits of 1.0

- Upright styles only; no italics.
- Four weights only: 400, 500, 600, 700. Barlow has nine weights (100–900); 100–300 and 800–900 are not built.
- Semi Condensed width only; Barlow also ships normal and Condensed widths.
- Cyrillic kerning: a new PairPos lookup carries 1242 pairs for the new Cyrillic glyphs, derived from the parent's Latin kern by left/right side profiles; pairs of shared Latin-glyph letters keep the parent's own values.
- New glyphs are unhinted (the parent TrueType instructions do not cover them).
- 21 letters are Plex outlines (list above); they match in width, weight and height, not in drawing.
- No design sources (UFO/Glyphs); only the build script and the parent binaries are included.
- No EOT and no variable GX fonts (Barlow's repo has both).
