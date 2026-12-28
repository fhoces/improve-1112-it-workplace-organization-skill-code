"""One command: python3 code/run_all.py <inputs folder> [--settings code/settings.json] [--out out]

Builds WO (Table 3), splits firms at the median (high/low), and estimates the production function with four quadrant
dummies (Table 9A, 9B, 9C) of Bresnahan, Brynjolfsson and Hitt, NBER WP 7136 (1999). Written from the paper; never
run on the authors' data.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("--settings", default=os.path.join(HERE, "settings.json"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "out"))
    a = ap.parse_args(argv)
    if not os.path.isdir(a.inputs):
        build.stop("inputs folder not found: " + a.inputs)
    s = build.load_settings(a.settings)
    os.makedirs(a.out, exist_ok=True)
    survey, cii, comp, defl = build.read_inputs(a.inputs, s)
    flow = [("survey firms", len(survey)), ("CII firm-years", len(cii)), ("Compustat firm-years", len(comp))]
    df = build.assemble(survey, cii, comp, defl, s, flow)
    rows, other_se = [], []
    for panel, first, second in s["panels"]:
        d = build.prepare_panel(df, survey, s, first, second, flow)
        res, n, r2 = build.ols(d, s["se_type"])
        chi2, p = build.chi_square(d)
        for cell in ["D_hh", "D_hl", "D_lh", "D_ll"]:
            r = res[res.term == cell]
            rows.append({"panel": panel, "first": first, "second": second, "cell": cell[2:],
                         "delta": float(r.coef.iloc[0]) if len(r) else 0.0,
                         "se": float(r.se.iloc[0]) if len(r) else float("nan"),
                         "n_cell": int(d[cell].sum()), "n_total": n, "r2": round(r2, 6),
                         "chi2": round(chi2, 4), "chi2_p": p, "se_type": s["se_type"]})
        for t in ["classical", "hc1", "cluster_firm"]:
            rt, _, _ = build.ols(d, t)
            r = rt[rt.term == "D_hh"]
            other_se.append({"panel": panel, "se_type": t, "delta_hh": float(r.coef.iloc[0]), "se_hh": float(r.se.iloc[0])})
    import pandas as pd
    pd.DataFrame(rows).to_csv(os.path.join(a.out, "table9.tsv"), sep="\t", index=False, float_format="%.6g")
    pd.DataFrame(other_se).to_csv(os.path.join(a.out, "table9_se_variants.tsv"), sep="\t", index=False, float_format="%.6g")
    with open(os.path.join(a.out, "sample_flow.tsv"), "w") as f:
        f.write("step\trows\tdropped\n")
        for t in flow:
            f.write(t[0] + "\t" + str(t[1]) + "\t" + (str(t[2]) if len(t) > 2 else "") + "\n")
    with open(a.settings) as f:
        raw = json.load(f)
    with open(os.path.join(a.out, "choices.tsv"), "w") as f:
        f.write("switch\tvalue\toptions\twhere in the paper\n")
        for k, v in raw.items():
            if k.startswith("_"):
                continue
            f.write(f"{k}\t{json.dumps(v['value'])}\t{json.dumps(v.get('options', ''))}\t{v['where']}\n")
    print(pd.DataFrame(rows)[["panel", "cell", "delta", "se", "n_cell"]].to_string(index=False))


if __name__ == "__main__":
    main()
