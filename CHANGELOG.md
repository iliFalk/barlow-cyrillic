# Changelog

## 1.0.0 — 2026-12-31

- First public release: Cyrillic set for Barlow in three widths (Barlow Cyrillic, Barlow Semi Condensed Cyrillic, Barlow Condensed Cyrillic), all nine weights 100–900, upright and italic — 54 styles.
- Formats: TTF (autohinted), OTF (CFF), WOFF, WOFF2; OFL 1.1 and IBM Plex licence files.
- Full Cyrillic including extended be/uk/sr/mk letters: Є І Ї Ґ Ў Ђ Ћ Љ Њ Џ Ѕ Ј Ѓ Ќ; lowercase к rebuilt from Barlow k.
- Cyrillic kerning added to GPOS; weights 100–900; italics; all new glyphs hinted with ttfautohint.
- Weight and width normalisation: donor stroke matched to Barlow sw, baseline and x-height aligned; heavy multi-stem letters widened; ы/ь/ъ counters kept.
- UFO3 sources for all 54 styles (`sources/ufo/*.ufoz`), generated from the release TTFs.
- Specimens: compare, pangram, extended Cyrillic, kerning, weights, italics, three widths.
- Known limits: 21 letters use IBM Plex Sans / IBM Plex Sans Condensed outlines; 800/900 use thickened Plex Bold donors; no variable GX, EOT or Glyphs master; UFO sources are outline exports, not interpolation masters.
