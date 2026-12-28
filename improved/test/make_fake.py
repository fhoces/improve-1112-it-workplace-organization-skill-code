"""Made-up input files shaped like the data the paper describes (NBER WP 7136, Tables 1 and 2, section 4).

Sizes: 416 survey firms, 345 of them with the organization and skill items (71 blank rows); about 400 firms in the
Compustat panel 1987-1994 (unbalanced, a few blank values); about 370 firms in the CII file (Table 2 prints N=333 for its CII rows). Scales: items 1-5,
PACE and METH 1-3 in steps of 1/3; geometric means near those of Table 2. Nothing here is the authors' data.

The output is drawn with a known effect for the high IT - high WO cell (default 0.07), using a split computed here,
separately from code/build.py, so that the code can be tested for recovery.
Usage: python3 test/make_fake.py <folder> [--seed 1] [--hh 0.07]
"""
import argparse
import os

import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--hh", type=float, default=0.07)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    os.makedirs(a.folder, exist_ok=True)

    nf = 416
    ids = np.array([f"F{i:04d}" for i in range(1, nf + 1)])
    sector = rng.integers(1, 11, nf)
    org = rng.normal(size=nf)
    size = rng.normal(size=nf)  # log size shock
    item_spec = {"SMTEA": (2.11, 1.13), "QUALC": (2.85, 1.21), "TEAMB": (2.95, 1.17), "PROTE": (3.59, 0.95),
                 "BROAD": (3.25, 0.99)}
    sv = pd.DataFrame({"firm_id": ids})
    for c, (m, sd) in item_spec.items():
        sv[c] = np.clip(np.round(m + sd * (0.7 * org + 0.7 * rng.normal(size=nf))), 1, 5)
    for c, (m, sd) in {"PACE": (1.33, 0.37), "METH": (1.39, 0.38)}.items():
        sv[c] = np.clip(np.round((m + sd * (0.6 * org + 0.8 * rng.normal(size=nf))) * 3) / 3, 1, 3)
    skill_latent = 0.4 * org + 0.9 * rng.normal(size=nf)
    sv["SKILL"] = np.clip(np.round(3.60 + 0.86 * skill_latent), 1, 5)
    sv["EDUC"] = np.clip(np.round(2.48 + 0.66 * (0.5 * skill_latent + 0.8 * rng.normal(size=nf))), 1, 5)
    blank = rng.choice(nf, nf - 345, replace=False)
    sv.loc[blank, [c for c in sv.columns if c != "firm_id"]] = np.nan
    sv.to_csv(os.path.join(a.folder, "survey.csv"), index=False)

    # Compustat panel: 395 survey firms plus 20 others
    in_comp = rng.choice(nf, 395, replace=False)
    extra = np.array([f"X{i:04d}" for i in range(1, 21)])
    c_ids = np.concatenate([ids[in_comp], extra])
    c_sector = np.concatenate([sector[in_comp], rng.integers(1, 11, 20)])
    c_size = np.concatenate([size[in_comp], rng.normal(size=20)])
    c_org = np.concatenate([org[in_comp], rng.normal(size=20)])
    rows = []
    for fid, sec, sz, og in zip(c_ids, c_sector, c_size, c_org):
        start = rng.choice([1987] * 8 + [1988, 1989])
        stop_ = rng.choice([1994] * 8 + [1993, 1992])
        for yr in range(start, stop_ + 1):
            le = np.log(14.41) + 1.0 * sz + 0.3 * rng.normal()
            lk = np.log(1771.53) + 1.2 * sz + 0.6 * rng.normal()
            lit = np.log(11.86) + 1.1 * sz + 0.3 * og + 0.08 * (yr - 1990) + 0.6 * rng.normal()
            rows.append((fid, yr, sec, le, lk, lit))
    cp = pd.DataFrame(rows, columns=["firm_id", "year", "sector", "lemp", "lkap", "lit"])
    # CII: about 333 survey firms with IT data; some firm-years missing
    cii_firms = set(rng.choice(ids[in_comp], 370, replace=False))
    has_it = cp.firm_id.isin(cii_firms) & (rng.random(len(cp)) > 0.03)
    va_blank = rng.random(len(cp)) < 0.03

    # Independent split (this file's own code): kept rows have IT, VA, and WO items
    z = sv[["SMTEA", "QUALC", "TEAMB", "PROTE", "PACE", "METH"]]
    z = (z - z.mean()) / z.std(ddof=1)
    s = z.sum(axis=1, skipna=False)
    wo = pd.Series(((s - s.mean()) / s.std(ddof=1)).values, index=sv.firm_id)
    cp["WO"] = cp.firm_id.map(wo)
    kept = has_it & ~va_blank & cp.WO.notna()
    k = cp[kept].copy()
    fsec = k.groupby("firm_id").sector.agg(lambda v: v.value_counts().index[0])
    firms = k.drop_duplicates("firm_id")[["firm_id", "WO"]].copy()
    firms["sec"] = firms.firm_id.map(fsec)
    firms["hiWO"] = firms.WO > firms.groupby("sec").WO.transform("median")
    k["hiWO"] = k.firm_id.map(firms.set_index("firm_id").hiWO)
    k["hiIT"] = k.lit > k.groupby(["sector", "year"]).lit.transform("median")
    hh = (k.hiWO & k.hiIT).astype(float)
    cp["hh"] = 0.0
    cp.loc[k.index, "hh"] = hh

    sec_fx = dict(zip(range(1, 11), rng.normal(0, 0.3, 10)))
    yr_fx = dict(zip(range(1987, 1995), np.linspace(0, 0.1, 8)))
    lva = (np.log(946.53) - 0.65 * np.log(14.41) - 0.30 * np.log(1771.53) + 0.65 * cp.lemp + 0.30 * cp.lkap
           + cp.sector.map(sec_fx) + cp.year.map(yr_fx) + a.hh * cp.hh + rng.normal(0, 0.35, len(cp)))
    out = pd.DataFrame({
        "firm_id": cp.firm_id, "year": cp.year, "sector": cp.sector,
        "output": np.exp(lva + np.log(2431.59 / 946.53) + 0.3 * rng.normal(size=len(cp))),
        "value_added": np.where(va_blank, np.nan, np.exp(lva)),
        "labor_expense": np.exp(cp.lemp + np.log(530.33 / 14.41) + 0.2 * rng.normal(size=len(cp))),
        "nonit_capital": np.exp(cp.lkap),
        "employment": np.exp(cp.lemp)})
    out.to_csv(os.path.join(a.folder, "compustat.csv"), index=False, float_format="%.4f")
    cii = pd.DataFrame({"firm_id": cp.firm_id[has_it], "year": cp.year[has_it], "ITCAP": np.exp(cp["lit"][has_it])})
    cii.to_csv(os.path.join(a.folder, "cii.csv"), index=False, float_format="%.4f")
    defl = pd.DataFrame({"year": range(1987, 1995), "index": [100 * 0.85 ** i for i in range(8)]})
    defl.to_csv(os.path.join(a.folder, "it_deflator.csv"), index=False)
    print("made-up files in", a.folder, "| kept firm-years", int(kept.sum()), "| hh cells", int(hh.sum()))


if __name__ == "__main__":
    main()
