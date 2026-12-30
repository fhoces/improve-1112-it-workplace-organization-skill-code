# Improvement report: IT, workplace organization and skilled labor (code from the paper)

| | |
|---|---|
| Study | Information Technology, Workplace Organization, and the Demand for Skilled Labor: Firm-Level Evidence |
| Authors | Timothy F. Bresnahan, Erik Brynjolfsson and Lorin M. Hitt, 1999 (published in the Quarterly Journal of Economics, 2002) |
| Version used | NBER Working Paper 7136, May 1999, https://www.nber.org/papers/w7136 |
| Census score before | 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: code written from the paper for the main table; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 4.56 dollars at API list prices: 2.30 for the searches, the code and its checks and 2.26 for the second check and this repository |

## 1. Summary
The authors published neither code nor data, and their data are private: their own survey of firms, a commercial
database of computer equipment and licensed company accounts. This improvement adds code, written from the paper, that
goes from those three kinds of records to the main table of the paper (Table 9, the productivity of firms that combine
high IT with a decentralized workplace organization or a skilled workforce), with every step the paper leaves open as a
named switch. The new score says that the method now exists as runnable, tested code; the code has never run on the
authors' data, so it says nothing about whether the printed numbers can be obtained again.

## 2. What the authors published
The paper only. It prints the survey items, the formula of the workplace organization index, the regression and the
results, and no correlation matrix with values (the correlation tables print signs and significance only).
Places searched on 28 December 2026 for code or data of the authors or a deposit for the 2002 article: DataCite (no
record), GitHub repositories (two searches, none), Zenodo (nothing related), Crossref record of the article (no
supplement or data link), the research page of one author (links to the paper only), an old paper page of the same
author (now a redirect). Harvard Dataverse refused the script; openICPSR answered with a server error. The journal's
page refuses the script. The journal did not require a data deposit in 2002.

## 3. What was improved
`code/` builds the workplace organization index WO as the paper's Table 3 states: the six items SMTEA, QUALC, TEAMB,
PROTE, PACE and METH are standardized, summed and standardized again. It joins the firm-year panel of IT capital with
the firm-year panel of company accounts, places each firm-year high or low on IT and on the second complement at the
median among industry competitors, and estimates log output on log labor, log capital, the three quadrant dummies
(low-low omitted) and industry and year dummies, for the three panels of Table 9 (IT and skill, skill and WO, IT and
WO). It writes the deltas, their standard errors under three choices, the count in each cell, the chi-square test of
association and the count of rows kept at each step. `code/settings.json` holds every open choice.
`test/` makes files with the shape the paper describes (416 survey firms of which 345 answered, about 2,200 firm-years
from 1987 to 1994, the scales and means of Tables 1 and 2) and runs the checks.

## 4. How it was checked
On made-up files with a known effect for the high-high cell, three seeds: the estimate fell within three standard errors
of the planted value each time (0.197, 0.245, 0.181 against 0.20). WO equals an independent computation (largest gap
below 1e-15). The IT split puts exactly the firm-years above each sector-year median in the high group. Each firm-year
appears once. The rows kept add up across steps. The coefficient and its three kinds of standard error equal those of
the statsmodels package (gap below 1e-13). Every option of every switch runs. Six planted errors were each caught:
a merge on the firm alone, a split at the overall median, a sum of raw items, swapped cells, rows dropped in silence,
and a split of WO over all firms instead of within sector. A run from a clean copy gave byte-identical outputs.
A second check by another agent wrote its own version of the index, the splits and the regression from the paper and
ran it on the same made-up files: the three panels of Table 9 agree to every printed digit (high IT and high WO 0.0666,
standard error 0.0218, 613 firm-years, on a planted 0.07). The second check planted two errors of its own. Adding BROAD
to WO was caught. A WO split over all firms instead of within sector passed every check, because only the IT split
was checked; a check of the WO split was added and now fails on it. The second check also found that a value added of
zero made every estimate infinite; a zero or negative value now counts as missing and is counted in the rows dropped,
with a test. Neither fix moves any number on the made-up files.

## 5. What it does not do
It has never run on the authors' data, so no number of the paper is reproduced or tested. It does not build output,
value added, labor or capital from Compustat items: the paper gives that step only by citation (Hall 1990; Brynjolfsson
and Hitt 1997), and the code starts from those variables as Table 2 names them. It does not cover the correlation
tables (Tables 4 to 8) or the IT demand regression (Table 10). It holds no data.

## 6. Choices the paper does not state
Each is a switch in `code/settings.json`, listed with its place in the paper in `out/choices.tsv`. Defaults: value
added as output (the text names value added; the equation writes "Output"); employment as labor (Table 2 of the paper names log labor expense LLABOR and log output LOUTPUT, which favors the other option of each of these two switches; the text names value added); non-IT capital as
capital; the median taken within sector and year for IT and within sector for WO and skill; high means strictly above
the median; IT capital in levels, not per employee; standardization over all survey firms; WO missing when an item is
missing; ordinary least squares with classical standard errors (robust and firm-clustered errors are written beside
them); years 1987 to 1994. With the split within sector and year, the deflation of IT capital does not change any
firm's group, so no price index is needed; the switches that compare IT capital across years require one. On made-up
files with a planted effect of 0.20, single switches move the high-high estimate from 0.138 (median within sector
only) to 0.229 (labor expense as labor), so these choices matter.

## 7. How to get the data
The survey responses are held by the authors and have not been published. The IT capital data come from the Computer
Intelligence Infocorp installation database, a commercial product of the 1990s. Compustat is licensed (for example
through WRDS). Nothing was obtained in this improvement; `inputs/README-inputs.md` gives the three files and their
columns.

## 8. How to run it
Python 3.11 with numpy 1.26, pandas 2.2 and scipy 1.13 (statsmodels 0.14 only for one test). From the folder `improved/`:
`python3 test/make_fake.py test/fake` makes made-up files; `python3 code/run_all.py <inputs folder>` runs the chain and
writes `out/` (on made-up files: `python3 code/run_all.py test/fake`); `python3 test/test_all.py` runs the checks and
the planted errors and writes `test/test_results.txt`.

## 9. Files
No `original/` folder: the authors published no code or data. `improved/`: `code/` (build.py, run_all.py,
settings.json), `test/` (make_fake.py, test_all.py), `inputs/` (README-inputs.md, which gives the three files and their
columns, and SOURCES.tsv), `out/` (checks.txt, the checks and planted errors on made-up files; choices.tsv, every
switch with its place in the paper).
