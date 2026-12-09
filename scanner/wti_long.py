"""WTI原油の合図を防御方針Cに加えるかの検証（基準を先に固定）：
採用条件＝(1)日経2008-2026で最大下落が浅くなり、かつ年率リターンの低下が0.5ポイント以内 (2)2026年FOLIO配分でも最大下落が浅くなる。両方満たせば採用。"""
import json, os, numpy as np, pandas as pd, yfinance as yf
from policy_c import frac
P = os.path.join(os.path.dirname(__file__), "..", "data")
raw = yf.download(["^N225", "^SOX", "1615.T", "KBE", "HYG", "IEF", "CL=F"], start="2008-01-01", auto_adjust=True, progress=False)["Close"].ffill()
nk = raw["^N225"].dropna(); r = nk.pct_change().fillna(0)
oil = raw["CL=F"]; o5 = (oil.pct_change(5) >= 0.10)
def stat(f):
    x = (r * f.reindex(r.index).fillna(1.0))["2009-01-01":]; eq = (1 + x).cumprod(); yrs = len(x) / 245
    return {"cagr": round((eq.iloc[-1] ** (1 / yrs) - 1) * 100, 2), "mdd": round(((eq / eq.cummax()) - 1).min() * 100, 2)}
f0, _ = frac(nk, raw["^SOX"], raw["1615.T"], raw["KBE"], raw["HYG"], raw["IEF"])
f1, _ = frac(nk, raw["^SOX"], raw["1615.T"], raw["KBE"], raw["HYG"], raw["IEF"], extra=o5)
out = {"日経だけ": stat(pd.Series(1.0, index=nk.index)), "方針C": stat(f0), "方針C+WTI5日+10%": stat(f1), "WTI点灯日数": int(o5["2009":].sum())}
json.dump(out, open(os.path.join(P, "wti_long.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(out)
