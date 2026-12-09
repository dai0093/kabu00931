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
                    "sox": sox.pct_change() <= -0.04, "bk": bk.pct_change() <= -0.04,
                    "oil": raw["CL=F"].pct_change(5) >= 0.10})  # 2026-12-09追加：WTI 5日+10%以上（検証 robopro_oil）.reindex(Y.index).fillna(False)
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
_nm = {"n1": "日経1日≤−2%", "n3": "日経1日≤−3%", "n5": "日経5日≤−5%", "sox": "SOX前夜≤−4%", "bk": "銀行株1日≤−4%", "oil": "WTI 5日+10%以上"}
_rec = [{"date": str(d.date()), "sig": [_nm[k] for k in sig.columns if sig.loc[d, k]]} for d in sig.index[-11:-1] if sig.loc[d].any()]
out = {"fixedAt": "2026-12-09", "result": res, "monthly": mo, "today": {"recent": _rec, "cnt10": float(cnt.iloc[-1]), "frac_c": float(frac_c.iloc[-1]), "frac_b": float(frac_b.iloc[-1])},
       "note": "米国ETF円換算で代用・手数料税なし。暴落合図の『金融機関基準』は含まない"}
# --- 通知：暴落の合図で持つ割合が変わったら緊急、月が替わったら月末リバランス ---
fp = os.path.join(P, "robopro_unified.json")
try: old = json.load(open(fp, encoding="utf-8"))
except Exception: old = {}
fr = min(out["today"]["frac_b"], out["today"]["frac_c"])
prev = (old.get("state") or {}).get("frac")
if prev is None and fr < 1: prev = 1.0  # 初回：既に合図が出ていれば緊急として1回知らせる
last_m = (old.get("state") or {}).get("month")
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
cm = now.strftime("%Y-%m")
A = J["alloc"][-1]; sw = sum(A["w"])
ETF = [["1655 米国株", 1]], [["1475 TOPIX", .21], ["486A 欧州株", .79]], [["1658 新興国株", 1]], [["1656 米国債", 1]], [["2258 ハイイールド債", 1]], [["1566 新興国債", 1]], [["1659 米国リート", 1]], [["314A 金", 1]]
def plan(f):
    L = [f"持つ {round(f*100)}%・現金 {round((1-f)*100)}%"]
    if f > 0:
        for i, g in enumerate(ETF):
            for nm, sh in g:
                v = A["w"][i] / sw * sh * f * 100
                if v >= 0.05: L.append(f"{nm} {v:.1f}%")
    L.append(f"円の現金 {(1-f)*100:.1f}%")
    return "\n".join(L)
ev = list(old.get("events") or [])
title = None
if prev is not None and abs(fr - prev) > 1e-9:
    title = ("【緊急リバランス】暴落の合図" if fr < prev else "【戻しのリバランス】合図が解除") + f" 持つ {round(prev*100)}%→{round(fr*100)}%"
    body = f"合図 10営業日の最大 {int(out['today']['cnt10'])}本\n" + plan(fr) + "\n金額は配分タブで総額を入れて確認"
    ev.append({"at": now.isoformat(timespec="minutes"), "kind": "緊急" if fr < prev else "戻し", "from": prev, "to": fr})
elif last_m is not None and last_m != cm:
    title = f"【月末リバランス】{int(cm[5:])}月の配分 持つ {round(fr*100)}%"
    body = f"FOLIO配分（{A['from']}変更分）\n" + plan(fr) + f"\n月次ルール {round(out['today']['frac_b']*100)}%・暴落の合図 {round(out['today']['frac_c']*100)}%"
    ev.append({"at": now.isoformat(timespec="minutes"), "kind": "月末", "from": prev, "to": fr})
Tp = os.environ.get("NTFY_TOPIC")
if title and Tp:
    q = urllib.parse.urlencode({"title": title, "priority": "5" if "緊急" in title else "3", "click": "https://dai0093.github.io/kabu00931/signals.html#robo"})
    try: urllib.request.urlopen(urllib.request.Request(f"https://ntfy.sh/{Tp}?{q}", data=body.encode("utf-8"), method="POST"), timeout=30)
    except Exception as e: print("通知失敗", e)
out["state"] = {"frac": fr, "month": cm, "at": now.isoformat(timespec="minutes")}
out["events"] = ev[-30:]
json.dump(out, open(os.path.join(P, "robopro_unified.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
