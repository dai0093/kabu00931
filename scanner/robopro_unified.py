"""一本化の検証（2026-12-09固定）。配分＝FOLIO公表配分、持つ割合＝既存の2ルールのどちらか／両方、残りは円現金。
A FOLIO配分のみ / B +月次ルール（前月8資産均等>+3%で翌月0%） / C +暴落合図（防御方針Cの点灯数を全体に適用、10営業日の最大値、0本100%・1本50%・2本25%・3本以上0%）/ D B と C の小さい方。
日次で計算し、判定は前日終値まで（後出しなし）。"""
import json, os
import pandas as pd, yfinance as yf
P = os.path.join(os.path.dirname(__file__), "..", "data")
J = json.load(open(os.path.join(P, "robopro.json"), encoding="utf-8"))
T = ["VTI", "VEA", "VWO", "IEF", "HYG", "EMB", "VNQ", "GLD"]
raw = yf.download(T + ["JPY=X", "^N225", "^SOX", "1615.T"], start="2025-11-01", auto_adjust=True, progress=False)["Close"].ffill()
Y = raw[T].mul(raw["JPY=X"], axis=0).dropna()
r = Y.pct_change().fillna(0)
nk, sox, bk = raw["^N225"], raw["^SOX"], raw["1615.T"]
sig = pd.DataFrame({"n1": nk.pct_change() <= -0.02, "n3": nk.pct_change() <= -0.03, "n5": nk.pct_change(5) <= -0.05,
                    "sox": sox.pct_change() <= -0.04, "bk": bk.pct_change() <= -0.04}).reindex(Y.index).fillna(False)
cnt = sig.sum(axis=1).rolling(10, min_periods=1).max().shift(1).fillna(0)
frac_c = cnt.map(lambda n: 1.0 if n == 0 else 0.5 if n == 1 else 0.25 if n == 2 else 0.0)
# 月次ルール：月末の8資産均等（円）＞+3% → 翌月0%
me = Y.groupby(Y.index.to_period("M")).last(); ew = (me.pct_change().mean(axis=1) * 100)
frac_b = pd.Series(1.0, index=Y.index)
for d in Y.index:
    pm = d.to_period("M") - 1
    if pm in ew.index and ew[pm] > 3.0: frac_b[d] = 0.0
# FOLIO配分（変更日から適用）
W = pd.DataFrame(index=Y.index, columns=T, dtype=float)
for a in J["alloc"]:
    w = [x / sum(a["w"]) for x in a["w"]]; W.loc[W.index >= a["from"], T] = w
W = W.ffill().fillna(0).shift(1).fillna(0)
base = (W * r).sum(axis=1)
S = W.index >= "2025-12-30"
res = {}
for k, f in {"A": 1.0, "B": frac_b, "C": frac_c, "D": pd.concat([frac_b, frac_c], axis=1).min(axis=1)}.items():
    x = (base * f)[S]; eq = (1 + x).cumprod()
    res[k] = {"cum": round((eq.iloc[-1] - 1) * 100, 2), "mdd": round(((eq / eq.cummax()) - 1).min() * 100, 2),
              "cash_days": int(((f if isinstance(f, pd.Series) else pd.Series(1.0, index=W.index))[S] < 1).sum())}
mo = {}
for k, f in {"A": 1.0, "B": frac_b, "C": frac_c, "D": pd.concat([frac_b, frac_c], axis=1).min(axis=1)}.items():
    x = (base * f)[S]; mo[k] = {str(p): round(((1 + g).prod() - 1) * 100, 2) for p, g in x.groupby(x.index.to_period("M"))}
out = {"fixedAt": "2026-12-09", "result": res, "monthly": mo, "today": {"cnt10": float(cnt.iloc[-1]), "frac_c": float(frac_c.iloc[-1]), "frac_b": float(frac_b.iloc[-1])},
       "note": "米国ETF円換算で代用・手数料税なし。暴落合図の『金融機関基準』は含まない"}
json.dump(out, open(os.path.join(P, "robopro_unified.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
