"""Steps of the chain of Table 9 of Bresnahan, Brynjolfsson and Hitt (NBER WP 7136, 1999), written from the paper.

Never run on the authors' data. Each open choice is read from settings.json (see out/choices.tsv).
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

SURVEY_COLS = ["firm_id"]
CII_COLS = ["firm_id", "year", "ITCAP"]
COMPUSTAT_COLS = ["firm_id", "year", "sector", "output", "value_added", "labor_expense", "nonit_capital", "employment"]


def stop(msg):
    sys.stderr.write("STOP: " + msg + "\n")
    sys.exit(2)


def load_settings(path):
    with open(path) as f:
        raw = json.load(f)
    return {k: v["value"] for k, v in raw.items() if not k.startswith("_")}


def read_inputs(folder, s):
    import os
    files = {}
    for name in ["survey.csv", "cii.csv", "compustat.csv"]:
        p = os.path.join(folder, name)
        if not os.path.exists(p):
            stop("input file missing: " + name + " in the inputs folder (see inputs/README-inputs.md)")
        files[name] = pd.read_csv(p)
    need = {"survey.csv": SURVEY_COLS + s["wo_items"] + ["SKILL"], "cii.csv": CII_COLS, "compustat.csv": COMPUSTAT_COLS}
    for name, cols in need.items():
        miss = [c for c in cols if c not in files[name].columns]
        if miss:
            stop(name + " lacks columns " + ", ".join(miss))
    for name, keys in [("survey.csv", ["firm_id"]), ("cii.csv", ["firm_id", "year"]), ("compustat.csv", ["firm_id", "year"])]:
        if files[name].duplicated(keys).any():
            stop(name + " has duplicated keys " + "+".join(keys))
    deflator = None
    if s["it_deflator_file"]:
        p = os.path.join(folder, s["it_deflator_file"])
        if not os.path.exists(p):
            stop("deflator file missing: " + s["it_deflator_file"])
        deflator = pd.read_csv(p)
    return files["survey.csv"], files["cii.csv"], files["compustat.csv"], deflator


def zscore(x):
    return (x - x.mean()) / x.std(ddof=1)


def build_wo(survey, items, wo_missing, keep_firms=None):
    """Table 3: sum of standardized items, restandardized to mean 0, variance 1. One row per firm."""
    d = survey[["firm_id"] + items].copy()
    if keep_firms is not None:  # standardize_sample = regression
        d = d[d.firm_id.isin(keep_firms)]
    z = pd.DataFrame({c: zscore(d[c]) for c in items})
    if wo_missing == "complete":
        total = z.sum(axis=1, min_count=len(items))
    else:
        total = z.mean(axis=1) * len(items)
    return pd.DataFrame({"firm_id": d.firm_id.values, "WO": zscore(total).values})


def high_flag(x, groups, tie_rule):
    med = x.groupby(groups).transform("median")
    out = (x > med) if tie_rule == "above" else (x >= med)
    return out.where(x.notna())


def assemble(survey, cii, comp, deflator, s, flow):
    y0, y1 = s["years"]
    comp = comp[(comp.year >= y0) & (comp.year <= y1)].copy()
    flow.append(("compustat firm-years in the years", len(comp)))
    df = comp.merge(cii, on=["firm_id", "year"], how="inner", validate="one_to_one")
    flow.append(("after merge with CII on firm and year", len(df)))
    needs_defl = s["capital_var"] == "total" or s["split_group"] != "sector_year"
    if needs_defl:
        if deflator is None:
            stop("this setting compares IT capital across years: give it_deflator_file (year, index)")
        df = df.merge(deflator[["year", "index"]], on="year", how="left", validate="many_to_one")
        if df["index"].isna().any():
            stop("deflator lacks a year of the sample")
        df["ITCAP"] = df["ITCAP"] / df["index"]
    sector = comp.groupby("firm_id").sector.agg(lambda v: v.value_counts().index[0]).rename("firm_sector")
    df = df.merge(sector, on="firm_id", how="left", validate="many_to_one")
    return df


def prepare_panel(df, survey, s, first, second, flow):
    """Firm-year rows with both complements, production variables and the two high/low flags."""
    yv = s["output_var"]
    lv = s["labor_var"]
    d = df.copy()
    d["lY"] = np.log(d[yv])
    d["lL"] = np.log(d[lv])
    cap = d["nonit_capital"] + (d["ITCAP"] if s["capital_var"] == "total" else 0)
    d["lK"] = np.log(cap)
    d["IT"] = np.log(d["ITCAP"]) if s["it_measure"] == "level" else np.log(d["ITCAP"] / d["employment"])
    firm_vars = [v for v in (first, second) if v in ("WO", "SKILL")]
    # A zero or negative value has no log: it counts as missing (added at the second check; a zero made every estimate -inf)
    logs = ["lY", "lL", "lK", "IT"]
    d[logs] = d[logs].replace([np.inf, -np.inf], np.nan)
    n0 = len(d)
    d = d.dropna(subset=logs + ["sector"])
    flow.append((f"{first}x{second}: rows with positive production variables and IT", len(d), n0 - len(d)))
    # Firm-level complements, standardized over the survey (default) or the regression firms
    keep = None
    if s["standardize_sample"] == "regression":
        keep = set(d.firm_id)
    wo = build_wo(survey, s["wo_items"], s["wo_missing"], keep)
    sv = survey[["firm_id", "SKILL"]].merge(wo, on="firm_id", how="left", validate="one_to_one")
    n0 = len(d)
    d = d.merge(sv, on="firm_id", how="left", validate="many_to_one")
    assert len(d) == n0
    d = d.dropna(subset=firm_vars)
    flow.append((f"{first}x{second}: rows with the survey complements", len(d), n0 - len(d)))
    # High/low flags
    for v in (first, second):
        if v == "IT":
            grp = {"sector_year": ["sector", "year"], "sector": ["sector"], "all": None}[s["split_group"]]
            if grp is None:
                d["H_" + v] = high_flag(d[v], np.zeros(len(d)), s["tie_rule"])
            else:
                d["H_" + v] = high_flag(d[v], [d[g] for g in grp], s["tie_rule"])
        else:
            if s["median_population"] == "kept":
                firms = d.drop_duplicates("firm_id")[["firm_id", "firm_sector", v]]
            else:
                firms = sv[["firm_id", v]].merge(df.drop_duplicates("firm_id")[["firm_id", "firm_sector"]],
                                                 on="firm_id", how="inner").dropna()
            grp = None if s["split_group"] == "all" else firms["firm_sector"]
            if grp is None:
                firms["H"] = high_flag(firms[v], np.zeros(len(firms)), s["tie_rule"])
            else:
                firms["H"] = high_flag(firms[v], grp, s["tie_rule"])
            d = d.merge(firms[["firm_id", "H"]].rename(columns={"H": "H_" + v}), on="firm_id", how="left",
                        validate="many_to_one")
    a, b = d["H_" + first].astype(bool), d["H_" + second].astype(bool)
    d["D_hh"] = (a & b).astype(float)
    d["D_hl"] = (a & ~b).astype(float)
    d["D_lh"] = (~a & b).astype(float)
    d["D_ll"] = (~a & ~b).astype(float)
    return d


def ols(d, se_type, omit="D_ll"):
    cells = [c for c in ["D_hh", "D_hl", "D_lh", "D_ll"] if c != omit]
    sec = pd.get_dummies(d["sector"].astype(int), prefix="sec", dtype=float)
    yr = pd.get_dummies(d["year"].astype(int), prefix="yr", drop_first=True, dtype=float)
    X = pd.concat([d[["lL", "lK"] + cells].reset_index(drop=True), sec.reset_index(drop=True),
                   yr.reset_index(drop=True)], axis=1)
    names = list(X.columns)
    Xm = X.to_numpy(float)
    y = d["lY"].to_numpy(float)
    n, k = Xm.shape
    if np.linalg.matrix_rank(Xm) < k:
        stop("design matrix not of full rank")
    XtXi = np.linalg.inv(Xm.T @ Xm)
    beta = XtXi @ Xm.T @ y
    e = y - Xm @ beta
    if se_type == "classical":
        V = XtXi * (e @ e) / (n - k)
    elif se_type == "hc1":
        V = XtXi @ (Xm.T * e ** 2) @ Xm @ XtXi * n / (n - k)
    else:
        g = d["firm_id"].to_numpy()
        S = np.zeros((k, k))
        for gid in np.unique(g):
            sg = Xm[g == gid].T @ e[g == gid]
            S += np.outer(sg, sg)
        G = len(np.unique(g))
        V = XtXi @ S @ XtXi * (G / (G - 1)) * ((n - 1) / (n - k))
    se = np.sqrt(np.diag(V))
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    return pd.DataFrame({"term": names, "coef": beta, "se": se}), n, r2


def chi_square(d):
    t = pd.crosstab(d["D_hh"] + d["D_hl"], d["D_hh"] + d["D_lh"]).to_numpy()
    chi2, p, _, _ = stats.chi2_contingency(t, correction=False)
    return chi2, p
