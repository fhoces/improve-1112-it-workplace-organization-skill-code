"""Tests on made-up files, and planted errors that must make them fail.

Usage: python3 -I test/test_all.py   (writes test/test_results.txt)
"""
import copy
import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "code"))
import build  # noqa: E402

SETTINGS = build.load_settings(os.path.join(ROOT, "code", "settings.json"))
TRUTH = {"D_hh": 0.20, "D_hl": 0.0, "D_lh": 0.0}


def make(folder, seed):
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_fake.py"), folder, "--seed", str(seed), "--hh", str(TRUTH["D_hh"])],
                   check=True, capture_output=True)


def panel_9c(folder, s):
    survey, cii, comp, defl = build.read_inputs(folder, s)
    flow = []
    df = build.assemble(survey, cii, comp, defl, s, flow)
    d = build.prepare_panel(df, survey, s, "IT", "WO", flow)
    return survey, d, flow


# ---- checks: each returns (name, passed, detail)
def check_recovery(folder, s):
    _, d, _ = panel_9c(folder, s)
    res, n, _ = build.ols(d, s["se_type"])
    out = []
    for cell, t in TRUTH.items():
        r = res[res.term == cell]
        est, se = float(r.coef.iloc[0]), float(r.se.iloc[0])
        out.append(abs(est - t) < 3 * se)
    est = float(res[res.term == "D_hh"].coef.iloc[0])
    return "recovery of planted cell effects within 3 SE", all(out), f"hh {est:.4f} vs {TRUTH['D_hh']}"


def check_wo(folder, s):
    survey = pd.read_csv(os.path.join(folder, "survey.csv"))
    items = ["SMTEA", "QUALC", "TEAMB", "PROTE", "PACE", "METH"]
    a = survey[items].to_numpy(float)
    ok = ~np.isnan(a).any(axis=1)
    z = (a[ok] - a[ok].mean(0)) / a[ok].std(0, ddof=1)  # complete rows only: same as per-item here (blank rows are whole)
    t = z.sum(1)
    mine = (t - t.mean()) / t.std(ddof=1)
    wo = build.build_wo(survey, s["wo_items"], s["wo_missing"]).dropna()
    diff = float(np.max(np.abs(wo.WO.to_numpy() - mine))) if len(wo) == len(mine) else float("inf")
    return "WO equals an independent sum of z-scores", diff < 1e-9, f"max diff {diff:.2e}, n {len(wo)} vs {len(mine)}"


def check_split(folder, s):
    _, d, _ = panel_9c(folder, s)
    bad = 0
    for _, g in d.groupby(["sector", "year"]):
        med = np.median(g.IT.to_numpy())
        if int((g.IT > med).sum()) != int((g.D_hh + g.D_hl).sum()):
            bad += 1
        n = len(g)
        ties = int((g.IT == med).sum())
        share = (g.D_hh + g.D_hl).mean()
        if not (0.5 - (ties + 1) / n - 1e-12 <= share <= 0.5 + 1e-12):
            bad += 1
    return "IT split at the sector-year median", bad == 0, f"{bad} sector-years off"


def check_keys(folder, s):
    _, d, _ = panel_9c(folder, s)
    dup = int(d.duplicated(["firm_id", "year"]).sum())
    return "one row per firm and year", dup == 0, f"{dup} duplicated firm-years"


def check_flow(folder, s):
    _, d, flow = panel_9c(folder, s)
    steps = [f for f in flow if len(f) == 3]
    ok = all(steps[i][1] == steps[i - 1][1] - steps[i][2] for i in range(1, len(steps)))
    ok = ok and steps[-1][1] == len(d)
    return "sample flow adds up to the rows used", ok, f"last step {steps[-1][1]}, rows used {len(d)}"


def check_wo_split(folder, s):
    """Added at the second check: the WO split, within sector over distinct firms (a WO split pooled over sectors passed
    every other check)."""
    _, d, _ = panel_9c(folder, s)
    comp = pd.read_csv(os.path.join(folder, "compustat.csv"))
    sec = comp.groupby("firm_id").sector.agg(lambda v: v.value_counts().index[0])
    f = d.drop_duplicates("firm_id")[["firm_id", "WO"]].copy()
    f["sec"] = f.firm_id.map(sec)
    f["hi"] = f.WO > f.groupby("sec").WO.transform("median")
    got = d.drop_duplicates("firm_id").set_index("firm_id")[["D_hh", "D_lh"]].sum(axis=1).astype(bool)
    bad = int((f.set_index("firm_id").hi != got.reindex(f.firm_id).values).sum())
    return "WO split at the sector median over firms", bad == 0, f"{bad} firms off"


CHECKS = [check_recovery, check_wo, check_split, check_wo_split, check_keys, check_flow]


def run_checks(folder, s):
    return [c(folder, s) for c in CHECKS]


# ---- planted errors
def plant(kind):
    """Return a restore function after patching build in memory."""
    orig = {k: getattr(build, k) for k in ["assemble", "high_flag", "build_wo", "ols", "prepare_panel"]}

    if kind == "P1 merge on firm only":
        def assemble(survey, cii, comp, deflator, s, flow):
            comp = comp[(comp.year >= s["years"][0]) & (comp.year <= s["years"][1])]
            flow.append(("compustat firm-years in the years", len(comp)))
            df = comp.merge(cii.drop(columns="year"), on="firm_id", how="inner")
            flow.append(("after merge", len(df)))
            sector = comp.groupby("firm_id").sector.agg(lambda v: v.value_counts().index[0]).rename("firm_sector")
            return df.merge(sector, on="firm_id", how="left")
        build.assemble = assemble
    elif kind == "P2 split at the overall median":
        def high_flag(x, groups, tie_rule):
            return (x > x.median()).where(x.notna())
        build.high_flag = high_flag
    elif kind == "P3 raw items summed":
        def build_wo(survey, items, wo_missing, keep_firms=None):
            t = survey[items].sum(axis=1, min_count=len(items))
            return pd.DataFrame({"firm_id": survey.firm_id, "WO": (t - t.mean()) / t.std()})
        build.build_wo = build_wo
    elif kind == "P4 cells swapped (high-high read as high IT-low WO)":
        def prepare_panel(df, survey, s, first, second, flow):
            d = orig["prepare_panel"](df, survey, s, first, second, flow)
            d[["D_hh", "D_hl"]] = d[["D_hl", "D_hh"]].to_numpy()
            return d
        build.prepare_panel = prepare_panel
    elif kind == "P5 silent drop":
        def prepare_panel(df, survey, s, first, second, flow):
            d = orig["prepare_panel"](df, survey, s, first, second, flow)
            return d[d.year != 1990]
        build.prepare_panel = prepare_panel
    elif kind == "P6 WO split pooled over sectors":
        def prepare_panel(df, survey, s, first, second, flow):
            d = orig["prepare_panel"](df, survey, s, first, second, flow)
            h = d.WO > d.drop_duplicates("firm_id").WO.median()
            a = d["H_" + first].astype(bool)
            d["D_hh"], d["D_hl"] = (a & h).astype(float), (a & ~h).astype(float)
            d["D_lh"], d["D_ll"] = (~a & h).astype(float), (~a & ~h).astype(float)
            return d
        build.prepare_panel = prepare_panel

    def restore():
        for k, v in orig.items():
            setattr(build, k, v)
    return restore


def main():
    lines = []
    with tempfile.TemporaryDirectory() as tmp:
        for seed in (1, 2, 3):
            f = os.path.join(tmp, f"seed{seed}")
            make(f, seed)
            for name, ok, det in run_checks(f, SETTINGS):
                lines.append(f"seed {seed}\t{name}\t{'passed' if ok else 'FAILED'}\t{det}")
        f = os.path.join(tmp, "seed1")
        # each switch option runs
        import json
        raw = json.load(open(os.path.join(ROOT, "code", "settings.json")))
        for k, v in raw.items():
            if k.startswith("_") or "options" not in v:
                continue
            for opt in v["options"]:
                s = copy.deepcopy(SETTINGS)
                s[k] = opt
                if (k == "capital_var" and opt == "total") or (k == "split_group" and opt != "sector_year"):
                    s["it_deflator_file"] = "it_deflator.csv"
                try:
                    _, d, _ = panel_9c(f, s)
                    res, n, _ = build.ols(d, s["se_type"])
                    hh = float(res[res.term == "D_hh"].coef.iloc[0])
                    lines.append(f"switch\t{k}={opt} runs\tpassed\thh {hh:.4f}, n {n}")
                except SystemExit as e:
                    lines.append(f"switch\t{k}={opt} runs\tFAILED\tstop {e}")
        # our OLS against statsmodels, when installed
        try:
            import statsmodels.api as sm
            _, d, _ = panel_9c(f, SETTINGS)
            for t, kw in [("classical", {}), ("hc1", {"cov_type": "HC1"}),
                          ("cluster_firm", {"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(d.firm_id)[0]}})]:
                res, _, _ = build.ols(d, t)
                X = pd.concat([d[["lL", "lK", "D_hh", "D_hl", "D_lh"]].reset_index(drop=True),
                               pd.get_dummies(d.sector.astype(int), dtype=float).reset_index(drop=True),
                               pd.get_dummies(d.year.astype(int), drop_first=True, dtype=float).reset_index(drop=True)], axis=1)
                m = sm.OLS(d.lY.to_numpy(), X.to_numpy(float)).fit(**kw)
                diff = max(abs(m.params[2] - res.coef.iloc[2]), abs(m.bse[2] - res.se.iloc[2]))
                lines.append(f"ols\tD_hh and its {t} SE equal statsmodels\t{'passed' if diff < 1e-10 else 'FAILED'}\tmax diff {diff:.1e}")
        except ImportError:
            lines.append("ols\tstatsmodels comparison\tskipped\tstatsmodels not installed")
        # a missing deflator must stop
        s = copy.deepcopy(SETTINGS)
        s["capital_var"] = "total"
        try:
            panel_9c(f, s)
            lines.append("stop\tmissing deflator stops\tFAILED\tno stop")
        except SystemExit:
            lines.append("stop\tmissing deflator stops\tpassed\tclear stop")
        # a missing input must stop
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "code", "run_all.py"), os.path.join(tmp, "none")],
                           capture_output=True, text=True)
        stopped = r.returncode == 2 and "STOP: inputs folder not found" in r.stderr
        lines.append(f"stop\tmissing inputs folder stops\t{'passed' if stopped else 'FAILED'}\t{'clear stop' if stopped else 'no stop'}")
        # a zero value added counts as missing and leaves the estimates finite (added at the second check)
        z = os.path.join(tmp, "zero")
        os.makedirs(z)
        for name in ["survey.csv", "cii.csv"]:
            pd.read_csv(os.path.join(f, name)).to_csv(os.path.join(z, name), index=False)
        c = pd.read_csv(os.path.join(f, "compustat.csv"))
        c.loc[c.value_added.notna().idxmax(), "value_added"] = 0.0
        c.to_csv(os.path.join(z, "compustat.csv"), index=False)
        _, d0, _ = panel_9c(f, SETTINGS)
        _, dz, _ = panel_9c(z, SETTINGS)
        rz, _, _ = build.ols(dz, SETTINGS["se_type"])
        ok = bool(np.isfinite(rz.coef).all()) and len(dz) <= len(d0)
        lines.append(f"stop\tzero value added counts as missing\t{'passed' if ok else 'FAILED'}\trows {len(dz)} vs {len(d0)}")
        # planted errors: at least one check must fail for each
        for kind in ["P1 merge on firm only", "P2 split at the overall median", "P3 raw items summed",
                     "P4 cells swapped (high-high read as high IT-low WO)", "P5 silent drop",
                     "P6 WO split pooled over sectors"]:
            restore = plant(kind)
            try:
                res = run_checks(f, SETTINGS)
                failed = [n for n, ok, _ in res if not ok]
            except Exception as e:  # a crash also counts as caught
                failed = ["crash: " + type(e).__name__]
            finally:
                restore()
            lines.append(f"planted\t{kind} is caught\t{'passed' if failed else 'FAILED'}\tfailed: {'; '.join(failed) or 'none'}")
    txt = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "test_results.txt"), "w").write(txt)
    print(txt)
    if "FAILED" in txt:
        sys.exit(1)


if __name__ == "__main__":
    main()
