#!/usr/bin/env python3
"""Build the cross-reference data for connections.html.

Source: OpenBible.info cross references (CC BY), drawn mainly from the public-domain
Treasury of Scripture Knowledge and scored by community votes.
Download https://a.openbible.info/data/cross-references.zip and unzip it, then run:

    python3 tools/build_xrefs.py path/to/cross_references.txt

Writes
  data/xrefs/arcs.bin   - Uint16 triples (verseA, verseB, votes), one per connected pair of
                          verses, A < B, votes >= ARC_MIN. Verse numbers count every KJV verse
                          from Genesis 1:1 = 0 to Revelation 22:21 = 31101 (see data/bible/index.json).
  data/xrefs/<book>.json - for the side panel: {chapter: {verse: [[ref, votes], ...]}}
                          ref is "B.c.v" or "B.c.v-c.v" with B = book number (0 = Genesis).
                          Both directions are listed, votes >= LIST_MIN, at most LIST_MAX per verse.
"""
import csv, json, os, struct, sys
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARC_MIN = 5
LIST_MIN = 3
LIST_MAX = 15

OB = ['Gen','Exod','Lev','Num','Deut','Josh','Judg','Ruth','1Sam','2Sam','1Kgs','2Kgs','1Chr','2Chr',
      'Ezra','Neh','Esth','Job','Ps','Prov','Eccl','Song','Isa','Jer','Lam','Ezek','Dan','Hos','Joel',
      'Amos','Obad','Jonah','Mic','Nah','Hab','Zeph','Hag','Zech','Mal','Matt','Mark','Luke','John',
      'Acts','Rom','1Cor','2Cor','Gal','Eph','Phil','Col','1Thess','2Thess','1Tim','2Tim','Titus',
      'Phlm','Heb','Jas','1Pet','2Pet','1John','2John','3John','Jude','Rev']
BI = {a: i for i, a in enumerate(OB)}

index = json.load(open(os.path.join(ROOT, 'data/bible/index.json')))
books = list(index.keys())
assert len(books) == 66
counts = [index[b]['kjv'] for b in books]
start = []  # start[b][c] = global verse number of chapter c+1, verse 1
n = 0
for b in range(66):
    s = []
    for vc in counts[b]:
        s.append(n); n += vc
    start.append(s)
TOTAL = n

def parse(ref):
    """'Gen.1.1' -> (b, c, v) or None if outside the KJV numbering."""
    p = ref.split('.')
    if len(p) != 3 or p[0] not in BI: return None
    b, c, v = BI[p[0]], int(p[1]), int(p[2])
    if c < 1 or c > len(counts[b]) or v < 1 or v > counts[b][c - 1]: return None
    return b, c, v

def gidx(t): return start[t[0]][t[1] - 1] + t[2] - 1

def compact(ref):
    """'Prov.8.22-Prov.8.30' -> '19.8.22-8.30'"""
    parts = ref.split('-')
    a = parse(parts[0])
    if not a: return None
    s = f'{a[0]}.{a[1]}.{a[2]}'
    if len(parts) == 2:
        e = parse(parts[1])
        if e and e[0] == a[0] and (e[1], e[2]) > (a[1], a[2]):
            s += f'-{e[1]}.{e[2]}'
    return s

src = sys.argv[1] if len(sys.argv) > 1 else '/tmp/cross_references.txt'
pairs = {}
lists = {}  # (b,c,v) -> {compact_ref: votes}
skipped = 0
with open(src, encoding='utf-8') as f:
    r = csv.reader(f, delimiter='\t'); next(r)
    for row in r:
        if len(row) < 3: continue
        fr, to, votes = row[0], row[1], int(row[2])
        a, b = parse(fr.split('-')[0]), parse(to.split('-')[0])
        if not a or not b: skipped += 1; continue
        ga, gb = gidx(a), gidx(b)
        if ga == gb: continue
        k = (min(ga, gb), max(ga, gb))
        if votes > pairs.get(k, -10**9): pairs[k] = votes
        if votes >= LIST_MIN:
            for here, there in ((a, to), (b, fr)):
                cref = compact(there)
                if not cref: continue
                d = lists.setdefault(here, {})
                if votes > d.get(cref, -1): d[cref] = votes

out = os.path.join(ROOT, 'data/xrefs')
os.makedirs(out, exist_ok=True)
arcs = sorted((a, b, min(v, 65535)) for (a, b), v in pairs.items() if v >= ARC_MIN)
buf = array('H')
for a, b, v in arcs: buf.extend((a, b, v))
if sys.byteorder != 'little': buf.byteswap()
with open(os.path.join(out, 'arcs.bin'), 'wb') as f: buf.tofile(f)

per_book = {}
for (b, c, v), d in lists.items():
    top = sorted(d.items(), key=lambda kv: -kv[1])[:LIST_MAX]
    per_book.setdefault(b, {}).setdefault(str(c), {})[str(v)] = [[k, val] for k, val in top]
for b, data in per_book.items():
    with open(os.path.join(out, books[b] + '.json'), 'w') as f:
        json.dump(data, f, separators=(',', ':'))

print(f'{TOTAL} verses; {len(arcs)} arcs (votes >= {ARC_MIN}); '
      f'{sum(len(d) for d in lists.values())} panel entries before trimming; skipped {skipped} rows')
