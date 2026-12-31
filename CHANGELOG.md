# Changelog

## Unreleased

- Extended Cyrillic: uk (Є І Ї Ґ), be (Ў), sr/mk (Ђ Ћ Љ Њ Џ Ѕ Ј Ѓ Ќ); lowercase к rebuilt from Barlow k without the ascender.
- Issue #1 closed.
- Cyrillic kerning: 1242 new pair rules for the glyphs missing from the parent GPOS (issue #2).
- Issue #2 closed.
- Weights 100–900: Thin/ExtraLight/Light from native Barlow and Plex; ExtraBold/Black with Plex Bold donor thickened 30/55; donor stroke matched to Barlow sw, baseline and x-height aligned; ы/ь/ъ counter kept at 800/900; П Ш Щ Ц widened at heavy weights; ц/Ц descender leg restored.
- Issue #3 closed.
- Italic family for all nine weights: Barlow Italic base, new Cyrillic glyphs sheared 7°, reference-glyph sidebearings, italic GPOS kerning.
- Issue #4 closed.
- Hinting: all release TTFs pass through ttfautohint -n (defaults, the parent pipeline); new glyphs carry instructions.
- Issue #5 closed.
- Normal and Condensed widths: Barlow Cyrillic and Barlow Condensed Cyrillic families, upright and italic, all nine weights.
- Issue #6 closed.
- UFO3 sources for all 54 styles (`sources/ufo/*.ufoz`), generated from the release TTFs.
- Issue #7 closed (UFO only; EOT/GX skipped by decision).

## 1.0 — 2026-12-31

- First release: Cyrillic set for Barlow Semi Condensed, weights 400, 500, 600, 700.
- Formats: TTF, OTF (CFF), WOFF, WOFF2.
- Fixed name table, version 1.000, OFL and IBM Plex licence files.
- Specimens: three-font card and Latin/Cyrillic pangram page.
