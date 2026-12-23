"""検証136：検証135は点数の順番は当たる（AUC 0.7〜0.86）が、確率の値が高い側で大きすぎて5銘柄が不合格。
確率を「過去に同じ点数の帯だった日の実績の割合」に替えて、同じ合格条件で採点し直す（2回目の試行）。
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
A = walk(A.drop(columns="p"))
T = A.dropna().copy(); T["y"] = T.ret <= BIG; dd = sorted(T.d.unique()); mid = dd[len(dd) // 2]
def st(x):
    a, b = x.p[x.y].values, x.p[~x.y].values; al = x[x.p >= TH]; n = len(al)
    auc = float(np.mean([(v > b).mean() + .5 * (v == b).mean() for v in a])) if len(a) and len(b) else None
    return dict(n=len(x), big=int(x.y.sum()), base=round(100. * x.y.mean(), 1), auc=None if auc is None else round(auc, 2), alerts=n, hits=int(al.y.sum()), miss=int(x.y.sum() - al.y.sum()), prec=round(100. * al.y.mean(), 1) if n else None, pmean=round(100. * al.p.mean(), 1) if n else None)
def ok(s): return bool(s["auc"] and s["auc"] >= .65 and s["alerts"] >= 5 and s["prec"] >= 1.5 * s["base"] and .7 <= s["prec"] / s["pmean"] <= 1.4)
O = {}
for c in CODES:
    x = T[T.c == c]; h = x.d.sort_values().iloc[len(x) // 2]; a, f, l = st(x), st(x[x.d < h]), st(x[x.d >= h]); O[c] = {"ok": ok(f) and ok(l), **a, "first": f, "last": l}
    print("\n##", CODES[c], "合格" if O[c]["ok"] else "不合格"); print(" 全体", a); print(" 前半", f); print(" 後半", l); print(" 2026/7/2〜", st(x[x.d >= "2026-07-02"]))
print("\n## 全銘柄", st(T)); print(" 前半", st(T[T.d < mid])); print(" 後半", st(T[T.d >= mid]))
print("帯ごと：出した確率の平均→実際"); [print(f"  帯{b}: {x.p.mean():.1%} → {x.y.mean():.1%}（{int(x.y.sum())}/{len(x)}）前半{x.y[x.d < mid].mean():.1%} 後半{x.y[x.d >= mid].mean():.1%}") for b, x in T.groupby("b")]
print("最後の日", A[A.d == A.d.max()][["c", "sox", "vol", "score", "b", "k", "n", "p", "ret"]].to_string())
json.dump(O, open("data/bigdrop_check.json", "w"), ensure_ascii=False, indent=1)
