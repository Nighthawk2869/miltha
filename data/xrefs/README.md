# Cross-reference data (connections.html)

Built by `tools/build_xrefs.py` from the OpenBible.info cross references
(https://www.openbible.info/labs/cross-references/, **Creative Commons Attribution licence** — credit OpenBible.info),
which draw mainly on the public-domain *Treasury of Scripture Knowledge* and are scored by reader votes.

- `arcs.bin` — Uint16 triples (verseA, verseB, votes), A < B, votes ≥ 5. Verses are numbered through the whole
  KJV from Genesis 1:1 = 0 to Revelation 22:21 = 31101, using the chapter lengths in `data/bible/index.json`.
- `<book>.json` — `{chapter: {verse: [[ref, votes], ...]}}`, both directions, votes ≥ 3, at most 15 per verse.
  `ref` is `"B.c.v"` or `"B.c.v-c.v"`, where B is the book number (0 = Genesis … 65 = Revelation).
