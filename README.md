# Improvement of "Information Technology, Workplace Organization, and the Demand for Skilled Labor: Firm-Level Evidence" (Bresnahan, Brynjolfsson and Hitt)

NBER Working Paper 7136, 1999 (published in the Quarterly Journal of Economics, 2002). The version used is the working paper of May 1999.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for the main table of the paper (Table 9: productivity of firms that combine high or low IT with a high or low index of
workplace organization or of skill). **It holds code and no result.** The data are private, so the code has been run only on made-up files, and no
result was compared with the paper. **It has never run on the authors' data.**
Everything is in `improved/`. It holds none of the authors' materials and no data.

## Where to get the original materials

- **The paper**: https://www.nber.org/papers/w7136 (NBER Working Paper 7136). No code and no data of the authors were found for it.
  Section 2 of the report lists the places searched.
- **The survey of firms** (senior human resource managers, 1995 and 1996): held by the authors, not published.
- **IT capital by firm and year, 1987 to 1994**: the Computer Intelligence Infocorp installation database, a commercial product.
- **Company accounts**: Standard and Poor's Compustat, licensed (for example through WRDS). The paper builds output, value added, labor and
  capital by the procedures of Hall (1990) and Brynjolfsson and Hitt (1997); the code starts from those built variables.

`improved/inputs/README-inputs.md` gives the three files the code expects and their columns.

## Running

Python 3 with numpy, pandas and scipy (statsmodels for one test). From `improved/`:

    python3 test/make_fake.py test/fake     # made-up files
    python3 code/run_all.py test/fake       # the chain on them, outputs in out/
    python3 test/test_all.py                # checks and planted errors, about a minute

A holder of the data runs `python3 code/run_all.py <folder with survey.csv, cii.csv, compustat.csv>`. Every open choice is a switch in
`code/settings.json`.
