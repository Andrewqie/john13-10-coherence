#!/usr/bin/env python3
"""
unit_report.py: coherence report for one variation unit.

Applies the procedure of Wasserman and Gurry, A New Approach to Textual
Criticism, ch. 3 (tables 3.1-3.3), to a single variation unit:

  For every witness, rank all its relatives by pregenealogical coherence
  (closest = rank 1). Then find
    - the closest relative that has the SAME reading at this unit, and
    - the closest relative that has a DIFFERENT reading.
  A reading whose witnesses find same-reading relatives at rank 1 is well
  copied (strong coherence); a reading whose witnesses must go far down
  their lists has weak coherence, i.e. it probably arose more than once, or
  survives only in scattered witnesses.

Run coherence.py first; this script reads its output.

Usage
-----
    python3 unit_report.py RESULTS_FOLDER --unit "John.13.10/20-28"
        [--min-shared 1000] [--merge "d=c,i=h"] [--group "omission=j,k"]
        [--top "01,2718,579"] [--out report.md]

  --unit        unit address as in the apparatus: verse/from-to
  --min-shared  only relatives sharing at least this many variation units
                with a witness are ranked (default 1000). This keeps small
                fragments from appearing as "closest" on a handful of units.
  --merge       treat readings as one, e.g. "d=c" counts reading d as c
                (used here because d, ει, is an itacistic spelling of c, η)
  --group       define an extra group of readings to test together, e.g.
                "omission=j,k" asks how close the witnesses lacking the
                clause are to one another
  --top         list the top relatives of these witnesses
  --out         write the report to a Markdown file (default: print it)

Only the Python standard library is needed.
"""

import argparse
import collections
import csv
import gzip
import json
import os
import statistics
import sys


def load(results_folder):
    """Read the unit cache and the pairwise agreement table."""
    with gzip.open(os.path.join(results_folder, 'units.json.gz'), 'rt',
                   encoding='utf-8') as f:
        cache = json.load(f)
    units = {u: r for u, r in cache['units']}

    agreement = {}      # (w1, w2) -> (percent, units_compared), both orders
    with open(os.path.join(results_folder, 'pregenealogical_coherence.csv'),
              encoding='utf-8') as f:
        for row in csv.DictReader(f):
            value = (float(row['percent_agreement']), int(row['units_compared']))
            agreement[(row['witness_1'], row['witness_2'])] = value
            agreement[(row['witness_2'], row['witness_1'])] = value
    return units, agreement


def ranked_relatives(witness, readings, agreement, min_shared):
    """All relatives of a witness that are extant at this unit, closest first.

    Returns a list of (percent, relative). Only relatives that share at
    least min_shared variation units with the witness are included.
    """
    rel = [(agreement[(witness, o)][0], o)
           for o in readings
           if o != witness and (witness, o) in agreement
           and agreement[(witness, o)][1] >= min_shared]
    return sorted(rel, key=lambda x: (-x[0], x[1]))


def first_match(rel, test):
    """Rank and relative of the first relative whose reading passes test."""
    for rank, (pct, other) in enumerate(rel, 1):
        if test(other):
            return rank, other, pct
    return None


def fmt(hit, readings):
    if not hit:
        return '–'
    rank, other, pct = hit
    return f'{other} [{readings[other]}], rank {rank} ({pct:.1f}%)'


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('results')
    ap.add_argument('--unit', required=True)
    ap.add_argument('--min-shared', type=int, default=1000)
    ap.add_argument('--merge', default='')
    ap.add_argument('--group', action='append', default=[])
    ap.add_argument('--top', default='')
    ap.add_argument('--out')
    args = ap.parse_args()

    units, agreement = load(args.results)
    if args.unit not in units:
        sys.exit(f'Unit {args.unit} not found. Addresses look like "John.13.10/20-28".')
    readings = dict(units[args.unit])

    # Optional merging of readings, e.g. "d=c,i=h"
    merges = dict(m.split('=') for m in args.merge.split(',') if m)
    readings = {w: merges.get(r, r) for w, r in readings.items()}

    out = []
    title = f'Coherence report for {args.unit}'
    if merges:
        title += ' (merged: ' + ', '.join(f'{k}→{v}' for k, v in merges.items()) + ')'
    out += [f'# {title}', '',
            f'Relatives ranked only if they share at least {args.min_shared} '
            'variation units with the witness. First hands only.', '']

    # 1. Attestation
    by_reading = collections.defaultdict(list)
    for w, r in readings.items():
        by_reading[r].append(w)
    out += ['## Readings and witnesses', '', '| Reading | Witnesses | n |', '|---|---|---|']
    for r in sorted(by_reading):
        ws = sorted(by_reading[r], key=lambda x: (x[0] not in 'PL0', x))
        out.append(f'| {r} | {" ".join(ws)} | {len(ws)} |')
    out.append('')

    # 2. Summary per reading
    out += ['## Coherence of each reading', '',
            '| Reading | Witnesses | Ranked | Median rank of closest same-reading relative '
            '| Top relative shares the reading | No same-reading relative |',
            '|---|---|---|---|---|---|']
    for r in sorted(by_reading):
        ranks, none, ranked = [], [], 0
        for w in by_reading[r]:
            rel = ranked_relatives(w, readings, agreement, args.min_shared)
            if not rel:
                continue                       # fragment: too little overlap
            ranked += 1
            hit = first_match(rel, lambda o: readings[o] == r)
            (ranks.append(hit[0]) if hit else none.append(w))
        med = f'{statistics.median(ranks):g}' if ranks else '–'
        out.append(f'| {r} | {len(by_reading[r])} | {ranked} | {med} | '
                   f'{sum(1 for x in ranks if x == 1)} | {" ".join(none) or "–"} |')
    out.append('')

    # 3. Per-witness detail
    out += ['## Closest relatives of each witness', '',
            '| Witness | Reading | Closest relative with the same reading '
            '| Closest relative with a different reading | Ranked relatives |',
            '|---|---|---|---|---|']
    for r in sorted(by_reading):
        for w in sorted(by_reading[r]):
            rel = ranked_relatives(w, readings, agreement, args.min_shared)
            same = first_match(rel, lambda o: readings[o] == r)
            other = first_match(rel, lambda o: readings[o] != r)
            out.append(f'| {w} | {r} | {fmt(same, readings)} | '
                       f'{fmt(other, readings)} | {len(rel)} |')
    out.append('')

    # 4. Extra groups, e.g. all witnesses lacking the clause
    for g in args.group:
        name, members = g.split('=')
        members = set(members.split(','))
        out += [f'## Group "{name}" (readings {", ".join(sorted(members))})', '',
                '| Witness | Reading | Closest relative also in the group '
                '| Closest relative outside the group |', '|---|---|---|---|']
        for w in sorted(w for w, r in readings.items() if r in members):
            rel = ranked_relatives(w, readings, agreement, args.min_shared)
            inside = first_match(rel, lambda o: readings[o] in members)
            outside = first_match(rel, lambda o: readings[o] not in members)
            out.append(f'| {w} | {readings[w]} | {fmt(inside, readings)} | '
                       f'{fmt(outside, readings)} |')
        out.append('')

    # 5. Top relatives of selected witnesses
    if args.top:
        out += ['## Top relatives', '']
        for w in args.top.split(','):
            if w not in readings:
                out.append(f'- {w}: not extant at this unit')
                continue
            rel = ranked_relatives(w, readings, agreement, args.min_shared)[:6]
            out.append(f'- **{w}** [{readings[w]}]: ' +
                       ', '.join(f'{o} [{readings[o]}] {p:.1f}%' for p, o in rel))
        out.append('')

    text = '\n'.join(out)
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            f.write(text)
        print(f'written: {args.out}')
    else:
        print(text)


if __name__ == '__main__':
    main()
