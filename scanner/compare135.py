"""検証135：大幅安（前日比−5%以下）の確率を寄り前に出せるか。過去のデータだけで学習し、先の期間で採点する。
合格の条件（結果を見る前に固定）：銘柄ごとに、前半・後半とも AUC 0.65以上、かつ警報（20%以上）の的中率が普段の割合の1.5倍以上、
かつ警報時の平均確率と実際の割合の比が0.7〜1.4。合格した銘柄だけ画面に出す。"""
import json, os, sys
import numpy as np, pandas as pd, yfinance as yf
sys.path.insert(0, os.path.dirname(__file__))
from openlines_core import CODES
from bigdrop_core import *
def g(t):
    d = yf.download(t, period="12y", progress=False, auto_adjust=False)["Close"].squeeze().dropna(); d.index = pd.to_datetime(d.index).tz_localize(None).normalize(); return d
sox = g("^SOX"); A = pd.concat([feats(g(c + ".T"), sox).assign(c=c) for c in CODES]).sort_index().dropna(); A["p"] = np.nan; A = A.reset_index(names="d")
ds = np.array(sorted(A.d.unique())); print("期間", ds[0], ds[-1], "行", len(A))
for i in range(500, len(ds), 20):                              # 20営業日ごとに学習し直す
    w = fit(A[A.d < ds[i]]); m = (A.d >= ds[i]) & (A.d <= ds[min(i + 19, len(ds) - 1)])
    if w is not None: A.loc[m, "p"] = 1 / (1 + np.exp(-X(A[m]) @ w))
T = A.dropna().copy(); T["y"] = T.ret <= BIG; mid = ds[500 + (len(ds) - 500) // 2]
def st(x):
    a, b = x.p[x.y].values, x.p[~x.y].values; al = x[x.p >= TH]; n = len(al)
    auc = float(np.mean([(v > b).mean() + .5 * (v == b).mean() for v in a])) if len(a) and len(b) else None
    return dict(n=len(x), big=int(x.y.sum()), base=round(100 * x.y.mean(), 1), auc=None if auc is None else round(auc, 2), alerts=n, hits=int(al.y.sum()), miss=int(x.y.sum() - al.y.sum()), prec=round(100 * al.y.mean(), 1) if n else None, pmean=round(100 * al.p.mean(), 1) if n else None)
def ok(s): return bool(s["auc"] and s["auc"] >= .65 and s["alerts"] >= 5 and s["prec"] >= 1.5 * s["base"] and .7 <= s["prec"] / s["pmean"] <= 1.4)
O = {}
for c in CODES:
    x = T[T.c == c]; h = x.d.sort_values().iloc[len(x) // 2]; a, f, l = st(x), st(x[x.d < h]), st(x[x.d >= h]); O[c] = {"ok": ok(f) and ok(l), **a, "first": f, "last": l}
    print("\n##", CODES[c], "合格" if O[c]["ok"] else "不合格"); print(" 全体", a); print(" 前半", f); print(" 後半", l); print(" 2026/7/2〜", st(x[x.d >= "2026-07-02"]))
print("\n## 全銘柄", st(T)); print(" 前半", st(T[T.d < mid])); print(" 後半", st(T[T.d >= mid]))
print("確率の帯ごと（出した確率の平均→実際）"); [print(f"  {lo:.0%}〜{hi:.0%}: {x.p.mean():.1%} → {x.y.mean():.1%}（{len(x)}件）") for lo, hi in ((0, .02), (.02, .05), (.05, .1), (.1, .2), (.2, .3), (.3, .5), (.5, 1.01)) if len(x := T[(T.p >= lo) & (T.p < hi)])]
w = fit(A[A.d < ds[-1]]); print("係数", w, "\n最後の日", A[A.d == ds[-1]][["c", "sox", "vol", "p", "ret"]].to_string())
json.dump(O, open("data/bigdrop_check.json", "w"), ensure_ascii=False, indent=1)
# run2
