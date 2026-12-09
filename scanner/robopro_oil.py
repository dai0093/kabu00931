"""一本化の検証（2026-12-09固定）。配分＝FOLIO公表配分、持つ割合＝既存の2ルールのどちらか／両方、残りは円現金。
A FOLIO配分のみ / B +月次ルール（前月8資産均等>+3%で翌月0%） / C +暴落合図（防御方針Cの点灯数を全体に適用、10営業日の最大値、0本100%・1本50%・2本25%・3本以上0%）/ D B と C の小さい方。
日次で計算し、判定は前日終値まで（後出しなし）。"""
import json, os, urllib.parse, urllib.request, datetime as dt
import pandas as pd, yfinance as yf
P = os.path.join(os.path.dirname(__file__), "..", "data")
J = json.load(open(os.path.join(P, "robopro.json"), encoding="utf-8"))
T = ["VTI", "VEA", "VWO", "IEF", "HYG", "EMB", "VNQ", "GLD"]
raw = yf.download(T + ["JPY=X", "^N225", "^SOX", "1615.T", "CL=F"], start="2025-11-01", auto_adjust=True, progress=False)["Close"].ffill()
Y = raw[T].mul(raw["JPY=X"], axis=0).dropna()
r = Y.pct_change().fillna(0)
nk, sox, bk = raw["^N225"], raw["^SOX"], raw["1615.T"]
sig = pd.DataFrame({"n1": nk.pct_change() <= -0.02, "n3": nk.pct_change() <= -0.03, "n5": nk.pct_change(5) <= -0.05,
                    "sox": sox.pct_change() <= -0.04, "bk": bk.pct_change() <= -0.04}).reindex(Y.index).fillna(False)

wti = raw["CL=F"]
VAR = {"既存（合図5種）": {},
       "＋WTI 5日+10%以上（供給ショック）": {"o": wti.pct_change(5) >= 0.10},
       "＋WTI 1日+5%以上（急騰）": {"o": wti.pct_change() >= 0.05},
       "＋WTI 5日−10%以下（需要崩壊）": {"o": wti.pct_change(5) <= -0.10}}
me = Y.groupby(Y.index.to_period("M")).last(); ew = (me.pct_change().mean(axis=1) * 100)
frac_b = pd.Series([0.0 if (d.to_period("M") - 1) in ew.index and ew[d.to_period("M") - 1] > 3.0 else 1.0 for d in Y.index], index=Y.index)
W = pd.DataFrame(index=Y.index, columns=T, dtype=float)
for a in J["alloc"]:
    w = [x / sum(a["w"]) for x in a["w"]]; W.loc[W.index >= a["from"], T] = w
W = W.ffill().fillna(0).shift(1).fillna(0)
base = (W * r).sum(axis=1); S = W.index >= "2025-12-30"
def ev(f):
    x = (base * f)[S]; eq = (1 + x).cumprod()
    return round((eq.iloc[-1] - 1) * 100, 2), round(((eq / eq.cummax()) - 1).min() * 100, 2)
out = {"A FOLIOのみ": ev(pd.Series(1.0, index=Y.index))}
for k, extra in VAR.items():
    sg = sig.copy()
    for kk, v in extra.items(): sg[kk] = v.reindex(Y.index).fillna(False)
    cnt = sg.sum(axis=1).rolling(10, min_periods=1).max().shift(1).fillna(0)
    fc = cnt.map(lambda n: 1.0 if n == 0 else 0.5 if n == 1 else 0.25 if n == 2 else 0.0)
    f = pd.concat([frac_b, fc], axis=1).min(axis=1)
    hits = [str(d.date()) for d in (extra.get("o", pd.Series(False, index=Y.index)).reindex(Y.index).fillna(False))[S].pipe(lambda x: x[x]).index]
    out[k] = ev(f) + (hits,)
print(json.dumps(out, ensure_ascii=False, indent=1))
json.dump(out, open(os.path.join(P, "robopro_oil.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
