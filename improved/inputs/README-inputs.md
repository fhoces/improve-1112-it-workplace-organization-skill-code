# Inputs the code expects (none is public; this folder holds no data)

The code was written from the paper and has never run on the authors' data. Whoever holds the data puts three files
here, with these columns (names are ours; the authors' file layout is not known).

- `survey.csv`: one row per firm. `firm_id`; the survey items of Table 1 of the paper: `SMTEA`, `QUALC`, `TEAMB`,
  `PROTE` (scale 1-5), `PACE`, `METH` (scale 1-3), `SKILL` (1-5). Other columns are ignored. Blank = not answered.
- `cii.csv`: one row per firm and year. `firm_id`, `year`, `ITCAP` (IT capital stock, millions of dollars).
- `compustat.csv`: one row per firm and year. `firm_id`, `year`, `sector` (1 to 10, the ten sectors behind the nine
  sector dummies of the paper), `output`, `value_added`, `labor_expense`, `nonit_capital` (millions of constant
  dollars), `employment` (thousands).
- Optional `it_deflator.csv`: `year`, `index`. Needed only when IT capital is compared across years
  (capital_var = total, or split_group other than sector_year).

Made-up files of this shape: `python3 test/make_fake.py <folder>`.
