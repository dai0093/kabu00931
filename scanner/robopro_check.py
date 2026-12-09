"""検証：FOLIO配分 と FOLIO配分×資産ごとの判定（持たない資産は円現金）を、2026年のFOLIO配分変更日ごとの期間で比べる。
判定は各期間の開始日の前日までのデータだけで行う（後出しなし）。"""
import json, os
import yfinance as yf
P = os.path.join(os.path.dirname(__file__), "..", "data")
J = json.load(open(os.path.join(P, "robopro.json"), encoding="utf-8"))
T = ["VTI", "VEA", "VWO", "IEF", "HYG", "EMB", "VNQ", "GLD"]
RULE = ["200d", "200d", "200d", "mom252", "200d", "200d", "m10", "200d"]
raw = yf.download(T + ["JPY=X"], start="2024-06-01", auto_adjust=True, progress=False)["Close"].ffill().dropna()
Y = raw[T].mul(raw["JPY=X"], axis=0)
dates = [a["from"] for a in J["alloc"]] + [str(Y.index[-1].date())]
out = []; cA = cB = cE = 1.0
for k, a in enumerate(J["alloc"]):
    s, e = dates[k], dates[k + 1]
    past = Y[Y.index < s]
    if len(past) < 260: continue
    ok = []
    for i, t in enumerate(T):
        x = past[t]
        if RULE[i] == "200d": ok.append(bool(x.iloc[-1] > x.iloc[-200:].mean()))
        elif RULE[i] == "mom252": ok.append(bool(x.iloc[-1] > x.iloc[-253]))
        else:
            me = x.groupby(x.index.to_period("M")).last()
            me = me.iloc[:-1] if str(me.index[-1]) == s[:7] else me
            ok.append(bool(me.iloc[-1] > me.iloc[-10:].mean()))
    p0 = Y[Y.index < s].iloc[-1]; p1 = Y[Y.index < e].iloc[-1] if k + 1 < len(J["alloc"]) else Y.iloc[-1]
    r = [(p1[t] / p0[t] - 1) * 100 for t in T]
    w = a["w"]; sw = sum(w)
    rA = sum(w[i] * r[i] for i in range(8)) / sw
    rB = sum(w[i] * r[i] * ok[i] for i in range(8)) / sw
    rE = sum(r) / 8
    held = round(sum(w[i] for i in range(8) if ok[i]) / sw * 100, 1)
    cA *= 1 + rA / 100; cB *= 1 + rB / 100; cE *= 1 + rE / 100
    out.append({"from": s, "to": e, "ok": ok, "held_pct": held, "folio": round(rA, 2), "folio_filter": round(rB, 2), "ew": round(rE, 2)})
res = {"periods": out, "cum": {"folio": round((cA - 1) * 100, 2), "folio_filter": round((cB - 1) * 100, 2), "ew": round((cE - 1) * 100, 2)},
       "note": "円換算・米国ETFで代用。手数料・税は含まない。判定は期間開始前日までのデータ"}
json.dump(res, open(os.path.join(P, "robopro_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res["cum"]))
for o in out: print(o)
