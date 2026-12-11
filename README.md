# Pregenealogical Coherence at John 13:10

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25105088.svg)](https://doi.org/10.5281/zenodo.25105088)

Scripts, data references and results for the text-critical analysis of John 13:10 (εἰ μὴ τοὺς πόδας) in my PhD dissertation on John 13, Calvin Theological Seminary.

The analysis applies the first stage of the Coherence-Based Genealogical Method (CBGM), **pregenealogical coherence**, to the IGNTP's initial apparatus of the Greek manuscripts for the *Editio Critica Maior* (ECM) of John. It follows the procedure described in Tommy Wasserman and Peter J. Gurry, *A New Approach to Textual Criticism: An Introduction to the Coherence-Based Genealogical Method*, RBS 80 (Atlanta: SBL Press, 2017), ch. 3.

Pregenealogical coherence is the "percentage agreement between the texts of any two witnesses at all places of variation where both are extant and legible" (Wasserman and Gurry, 27). Genealogical coherence, the second stage of the CBGM, is not attempted here, because the editors' local stemmata for John have not been released.

## Data

The data are **not** included in this repository. They come from:

D. C. Parker, Bruce Morrill, and Ulrich B. Schmid, *An Apparatus of the Greek Manuscripts for the Editio Critica Maior of the Gospel of John*, positive apparatus, version 1.1 (Birmingham: International Greek New Testament Project / ITSEE, University of Birmingham, 2016), https://itseeweb.cal.bham.ac.uk/iohannes/ECMGreek/, licensed CC BY 4.0. Files used: `John_chapter_11.xml` to `John_chapter_21.xml`, downloaded 8 December 2026.

`data/SHA256SUMS` records the checksums of the files used, so that anyone can confirm they are working with the same version. `scripts/fetch_data.py` downloads the files and checks them.

The apparatus covers the 236 manuscripts (including 22 supplements) selected by the IGNTP for the ECM of John. It contains no versional or patristic evidence.

## Why John 11–21

The comparison uses the second half of the Gospel, in which 13:10 stands. The textual character of some witnesses changes between the two halves of John (block mixture); Codex Sinaiticus (01), for example, has a markedly different profile in John 1–8. Agreement figures taken from the whole Gospel, or from the *Text und Textwert* test passages (John 1–10 only), would therefore misrepresent the relationships that matter at 13:10.

## Method decisions

These choices affect the results:

| Decision | What was done |
|---|---|
| Hands | First hands only. Corrector readings (C, C1, C2, C3, Cca, A, …) are left out. A siglum without a hand marker counts as the reading of all hands. |
| Repeated lectionary passages | Where a lectionary contains the passage twice (e.g. L1091-1, L1091-2), only the first occurrence is used. |
| Decorations | r (regularized), V (*videtur*) and ᴷ (commentary manuscript) are ignored; a V reading is counted as the reading it appears to have. |
| Subreadings | Orthographic subreadings (e.g. *ao*) count as their parent reading (*a*). |
| Lacunae | Witnesses lacunose for a verse, or with a *lac* reading at a unit, are not counted at that unit. |
| Overlapping units | In a containing unit whose base reading lists no witnesses, that reading is given to every extant witness not cited elsewhere in the unit; witnesses absent from a nested unit are treated as not extant there. |
| Variation units | Only units with at least two different readings among first hands are counted: 3,012 of 5,670 apparatus units in John 11–21. |
| Ranking threshold | Relatives are ranked only if they share at least 1,000 variation units with the witness, so that small fragments do not appear as "closest" relatives. |
| No Majority Text cutoff | Unlike the INTF's online *Manuscript Clusters* tool (Wasserman and Gurry, 45–46), all relatives are reported, ranked by agreement. |
| Reading d at 13:10 | The editors list ει τους ποδας (d) separately. Because the same scribes write the same lection once with η and once with ει (L387, L425, L1091), d is treated as an itacistic spelling of η (c) in the "merged" report. Both reports are given. |

## Contents

```
scripts/
  coherence.py      reads the apparatus, computes agreement for every pair of witnesses
  unit_report.py    coherence report for any single variation unit
  fetch_data.py     downloads the apparatus files and verifies their checksums
results/
  pregenealogical_coherence.csv     all 17,831 witness pairs: % agreement, agreements, units compared
  units.json.gz                     cache of every unit and first-hand reading (used by unit_report.py)
  John13.10_as_edited.md            13:10, unit 20–28, readings as edited
  John13.10_merged_d-c_i-h.md       13:10, unit 20–28, with d merged into c and i into h
  John13.10_word_order.md           13:10, unit 14–18 (οὐκ ἔχει χρείαν / οὐ χρείαν ἔχει)
data/
  SHA256SUMS                        checksums of the apparatus files used
```

## How to reproduce

Requires Python 3.8 or later; no other packages.

```bash
python3 scripts/fetch_data.py data/apparatus --chapters 11-21
python3 scripts/coherence.py data/apparatus results
python3 scripts/unit_report.py results --unit "John.13.10/20-28" --group "omission=j,k" --top "01,2718,579,P66,038" --out results/John13.10_as_edited.md
python3 scripts/unit_report.py results --unit "John.13.10/20-28" --merge "d=c,i=h" --group "omission=j,k" --out results/John13.10_merged_d-c_i-h.md
```

Any other unit in John 11–21 can be analysed the same way; unit addresses follow the apparatus, e.g. `John.13.2/14-14`.

## Main results for John 13:10 (unit 20–28)

| Reading | Witnesses (first hands) | Median rank of closest same-reading relative |
|---|---|---|
| a ει μη τους ποδας νιψασθαι | 36 | 1 |
| c η τους ποδας νιψασθαι | 87 | 1 |
| b ει μη τους ποδας μονον νιψασθαι (P66, 038) | 2 | 98 |
| j νιψασθαι, i.e. without the clause (01, 2718) | 2 | 118 |

Both forms of the long reading (εἰ μή and ἤ) are strongly coherent. The omission of εἰ μὴ τοὺς πόδας and the addition of μόνον occur in unrelated witnesses: within the Greek tradition they arose more than once. Pregenealogical coherence alone does not decide which reading is original; see the dissertation for the full argument, including the versional and patristic evidence.

## Use of AI assistance

I used Claude Code (Anthropic) to help me write these programs and run the data.

## Licences

- Code (`scripts/`): MIT License, see `LICENSE`.
- Results (`results/`): derived from the IGNTP apparatus and shared under CC BY 4.0, with attribution to the International Greek New Testament Project as the source of the data. Changes made: the apparatus was reduced to first-hand readings and used to compute agreement figures, as described above.

## Citation

If you use these scripts or results, please cite the archived version:

Jiabin Qie, *Pregenealogical Coherence at John 13:10*, version 1.0 (Zenodo, 2026), https://doi.org/10.5281/zenodo.25105088.

See also `CITATION.cff`.

Jiabin Qie, PhD Candidate, Calvin Theological Seminary, Grand Rapids, Michigan
