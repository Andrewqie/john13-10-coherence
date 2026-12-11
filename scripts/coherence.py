#!/usr/bin/env python3
"""
coherence.py: pregenealogical coherence from the IGNTP/ECM apparatus of John.

What this script does
---------------------
1. Reads the chapter files of the IGNTP's positive apparatus of the Greek
   manuscripts of John (TEI XML, version 1.1), e.g. John_chapter_11.xml ...
   John_chapter_21.xml.
2. For every variation unit, records the reading of each witness (first
   hands only; see "Decisions" below).
3. Keeps only the units where the witnesses actually differ.
4. For every pair of witnesses, counts the units where both are extant and
   how many of those they agree on. Agreement / units compared = the
   pregenealogical coherence of the pair (Wasserman and Gurry, A New
   Approach to Textual Criticism, 27).
5. Writes:
   - a CSV with every pair of witnesses (percent agreement, units compared);
   - a compressed JSON cache of all units and readings, which
     unit_report.py uses to analyse a single variation unit.

Decisions (these affect the results; see also README.md)
---------------------------------------------------------
- Hands: only the first hand of each manuscript is used. Readings of
  correctors (C, C1, C2, C3, Cca, A, ...) are ignored. A siglum without a
  hand marker counts as the reading of all hands.
- Lectionaries that contain a passage twice are cited as L1091-1, L1091-2,
  etc. Only the first occurrence (-1) is used.
- Decorations are ignored: r (regularized), V (vid, the reading is counted
  as the reading it appears to have), and the superscript K (commentary
  manuscript).
- Subreadings (e.g. "ao", an orthographic subreading of "a") count as their
  parent reading.
- Lacunae: witnesses listed as lacunose for the whole verse, or with a
  "lac" reading at a unit, are not counted at that unit.
- Overlapping units: in a containing unit whose base reading lists no
  witnesses, that reading is assigned to every extant witness not listed
  elsewhere in the unit. Witnesses absent from a nested unit are treated as
  not extant there, as in the apparatus itself.
- Only units with at least two different readings among the first hands
  count as variation units.

Usage
-----
    python3 coherence.py DATA_FOLDER RESULTS_FOLDER

DATA_FOLDER holds the John_chapter_*.xml files. Every chapter file found
there is used, so put in only the chapters you want to compare (this study
uses chapters 11-21).

Only the Python standard library is needed (Python 3.8 or later).
"""

import collections
import csv
import glob
import gzip
import json
import os
import re
import statistics
import sys
import xml.etree.ElementTree as ET

NS = '{http://www.tei-c.org/ns/1.0}'   # TEI namespace used in the XML files

# A siglum such as "1424ᴷr", "P66*r", "L1091-1", "1571S", "04C2" consists of
# the manuscript number, an optional supplement marker S (S, S2 ...), and
# then hand markers and decorations. This pattern separates the first two
# parts from the rest.
SIGLUM = re.compile(r'^(P\d+|L\d+|\d+)(S\d?)?(.*)$')


def parse_siglum(siglum):
    """Split an apparatus siglum into (witness, occurrence, hand_rank).

    Returns None for sigla that are not first hands (correctors, alternative
    readings), so that the caller can skip them.

    witness     the manuscript as a witness, e.g. "1424", "P66", "1571S"
    occurrence  1 for the first occurrence of a passage in a lectionary,
                2 for the second, and so on (1 for everything else)
    hand_rank   0 if the siglum explicitly marks the first hand ("*"),
                1 if it has no hand marker; used to prefer "*" when both
                forms occur in one unit
    """
    siglum = siglum.replace('ᴷ', '')          # commentary-manuscript marker
    m = SIGLUM.match(siglum)
    if not m:
        return None
    witness = m.group(1) + (m.group(2) or '')
    rest = m.group(3)

    # Repeated lectionary passages: "-1", "-2" (possibly followed by r or V)
    occurrence = 1
    dup = re.search(r'-(\d+)[rV]*$', rest)
    if dup:
        occurrence = int(dup.group(1))
        rest = rest[:dup.start()]
    rest = re.sub(r'-.*$', '', rest)          # other lection identifiers

    # Remove the decorations r (regularized) and V (vid)
    rest = rest.replace('r', '').replace('V', '')

    if rest == '*':                            # explicit first hand
        return witness, occurrence, 0
    if rest == '':                             # no hand marker: all hands
        return witness, occurrence, 1
    return None                                # C, C2, A, ...: corrector etc.


def parent_reading(label, rdg_type):
    """Count an orthographic subreading (e.g. 'ao', 'ao2') as its parent ('a')."""
    if rdg_type == 'subreading':
        return re.sub(r'o\d*$', '', label)
    return label


def chapter_number(path):
    return int(re.search(r'_(\d+)\.xml$', path).group(1))


def read_apparatus(folder):
    """Return a list of (unit_id, {witness: reading}) for every apparatus unit."""
    files = sorted(glob.glob(os.path.join(folder, 'John_chapter_*.xml')),
                   key=chapter_number)
    if not files:
        sys.exit(f'No John_chapter_*.xml files found in {folder}')

    units = []
    for path in files:
        root = ET.parse(path).getroot()

        # All witnesses named in the file header (needed for overlapping units)
        all_witnesses = set()
        for w in root.iter(NS + 'witness'):
            p = parse_siglum(w.get('n') or '')
            if p:
                all_witnesses.add(p[0])

        apps = list(root.iter(NS + 'app'))

        # Witnesses lacunose for a whole verse: <app type="lac" n="John.13.10">
        verse_lacunose = collections.defaultdict(set)
        for app in apps:
            if app.get('type') == 'lac':
                for rdg in app.findall(NS + 'rdg'):
                    for s in (rdg.get('wit') or '').split():
                        p = parse_siglum(s)
                        if p:
                            verse_lacunose[app.get('n')].add(p[0])

        # The variation units proper: <app type="main" n="John.13.10" from="20" to="28">
        for app in apps:
            if app.get('type') != 'main':
                continue
            verse = app.get('n')
            unit_id = f"{verse}/{app.get('from')}-{app.get('to')}"

            best = {}            # witness -> ((occurrence, hand_rank), reading)
            lacunose = set()
            unlisted = []        # readings that list no witnesses (overlaps)

            for rdg in app.findall(NS + 'rdg'):
                label = parent_reading(rdg.get('n'), rdg.get('type'))
                wit = rdg.get('wit')
                if not wit:
                    unlisted.append(label)
                    continue
                for s in wit.split():
                    p = parse_siglum(s)
                    if not p:
                        continue                     # corrector: skip
                    witness, occurrence, hand_rank = p
                    if rdg.get('type') == 'lac':
                        lacunose.add(witness)
                        continue
                    key = (occurrence, hand_rank)
                    # Keep the first occurrence, and "*" before an unmarked siglum
                    if witness not in best or key < best[witness][0]:
                        best[witness] = (key, label)

            readings = {w: r for w, (k, r) in best.items() if w not in lacunose}

            # Containing unit of an overlap: give its unlisted reading to every
            # extant witness that is not cited elsewhere in this unit.
            if unlisted:
                listed = set(best) | lacunose | verse_lacunose[verse]
                for w in all_witnesses - listed:
                    readings[w] = unlisted[0]

            units.append((unit_id, readings))
    return files, units


def pairwise_agreement(variation_units):
    """Count agreements and comparisons for every pair of witnesses."""
    agree = collections.Counter()
    compared = collections.Counter()
    for _, readings in variation_units:
        items = list(readings.items())
        for i in range(len(items)):
            a, ra = items[i]
            for j in range(i + 1, len(items)):
                b, rb = items[j]
                pair = (a, b) if a < b else (b, a)
                compared[pair] += 1
                if ra == rb:
                    agree[pair] += 1
    return agree, compared


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    data_folder, results_folder = sys.argv[1], sys.argv[2]
    os.makedirs(results_folder, exist_ok=True)

    files, units = read_apparatus(data_folder)

    # Only places where the first hands actually differ are variation units
    variation_units = [(u, r) for u, r in units if len(set(r.values())) >= 2]
    witnesses = sorted({w for _, r in variation_units for w in r})

    agree, compared = pairwise_agreement(variation_units)

    # 1. CSV of all pairs
    csv_path = os.path.join(results_folder, 'pregenealogical_coherence.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        out = csv.writer(f)
        out.writerow(['witness_1', 'witness_2', 'percent_agreement',
                      'agreements', 'units_compared'])
        for (a, b), n in sorted(compared.items()):
            out.writerow([a, b, round(agree[(a, b)] / n * 100, 2),
                          agree[(a, b)], n])

    # 2. Cache of units and readings for unit_report.py
    cache_path = os.path.join(results_folder, 'units.json.gz')
    with gzip.open(cache_path, 'wt', encoding='utf-8') as f:
        json.dump({'chapters': [chapter_number(p) for p in files],
                   'units': units,
                   'variation_units': [u for u, _ in variation_units]}, f)

    # Summary
    print(f'chapter files: {len(files)}')
    print(f'apparatus units: {len(units)}; variation units: {len(variation_units)}')
    print(f'first-hand witnesses: {len(witnesses)}; pairs: {len(compared)}')
    big = [agree[p] / n * 100 for p, n in compared.items() if n >= 1000]
    if big:
        print('pairs sharing at least 1,000 units: %d (median agreement %.1f%%)'
              % (len(big), statistics.median(big)))
    print(f'written: {csv_path}\n         {cache_path}')


if __name__ == '__main__':
    main()
