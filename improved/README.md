# Code for Table 9 of Bresnahan, Brynjolfsson and Hitt (1999), written from the paper

What this is, how it was checked and what it does not do: see [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/`: `run_all.py <inputs folder>` builds the workplace organization index (Table 3), the median splits and the three panels of Table 9.
  `settings.json` holds every choice the paper leaves open, with its place in the paper.
- `test/`: `make_fake.py <folder>` makes made-up files of the shape the paper describes; `test_all.py` runs the checks and planted errors.
- `inputs/`: the files the code expects (no data).
- `out/`: the checks on made-up files and the list of choices.
