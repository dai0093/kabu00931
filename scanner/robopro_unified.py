"""配分の一本化（2026-12-09）。持つ割合 ＝ min(防御方針Cの持ち高, 月次ルール)。中身＝FOLIO公表配分、残りは円の現金。
防御方針Cの今日の値は data/defense.json（finwatch.py）をそのまま使う＝画面の全タブで同じ値。検証は policy_c.py で同じ規則を再現。"""
import sys as _s2,os as _o2;_s2.path.insert(0,_o2.path.dirname(_o2.path.abspath(__file__)));import yf_fix  # Yahooの日足の欠けを補う
import sys as _s,os as _o;_s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)));import ntfy_once
import json, os, urllib.parse, urllib.request, datetime as dt
import pandas as pd, yfinance as yf
from policy_c import frac as pc_frac
P = os.path.join(os.path.dirname(__file__), "..", "data")
J = json.load(open(os.path.join(P, "robopro.json"), encoding="utf-8"))
DEF = json.load(open(os.path.join(P, "defense.json"), encoding="utf-8"))
T = ["VTI", "VEA", "VWO", "IEF", "HYG", "EMB", "VNQ", "GLD"]
X = ["JPY=X", "^N225", "^SOX", "1615.T", "KBE", "CL=F"]
raw = yf.download(T + X, start="2025-06-01", auto_adjust=True, progress=False, threads=False)["Close"].ffill()  # 2026-12-19：並列取得でyfinanceの一時DBが「database is locked」になり失敗していた
Y = raw[T].mul(raw["JPY=X"], axis=0).dropna(); r = Y.pct_change().fillna(0)
nk = raw["^N225"].reindex(Y.index).ffill()
fc, S = pc_frac(nk, raw["^SOX"], raw["1615.T"], raw["KBE"], raw["HYG"], raw["IEF"])
me = Y.groupby(Y.index.to_period("M")).last(); ew = me.pct_change().mean(axis=1) * 100
fb = pd.Series([0.0 if (d.to_period("M") - 1) in ew.index and ew[d.to_period("M") - 1] > 3.0 else 1.0 for d in Y.index], index=Y.index)
W = pd.DataFrame(index=Y.index, columns=T, dtype=float)
for a in J["alloc"]:
    W.loc[W.index >= a["from"], T] = [x / sum(a["w"]) for x in a["w"]]
W = W.ffill().fillna(0).shift(1).fillna(0); base = (W * r).sum(axis=1); Sx = W.index >= "2025-12-30"
def ev(f):
    x = (base * f)[Sx]; eq = (1 + x).cumprod()
    return {"cum": round((eq.iloc[-1] - 1) * 100, 2), "mdd": round(((eq / eq.cummax()) - 1).min() * 100, 2)}
res = {"A": ev(pd.Series(1.0, index=Y.index)), "D": ev(pd.concat([fb, fc], axis=1).min(axis=1))}
_nm = {"n1": "日経1日≤−2%", "n3": "日経1日≤−3%", "n5": "日経5日≤−5%", "sox": "SOX前夜≤−4%", "bk": "銀行群1日≤−4%", "base": "金融機関基準"}
# 今日の値：防御方針Cは公式の判定（defense.json）を採用
tc = float(DEF.get("target", 1.0)); tb = float(fb.iloc[-1]); fr = min(tc, tb)
flags = (DEF.get("today") or {}).get("flags") or {}
hist = [h for h in (DEF.get("history") or []) if h.get("score")][-20:]
out = {"fixedAt": "2026-12-09", "result": res,
       "today": {"frac_c": tc, "frac_b": tb, "frac": fr, "max20": DEF.get("hold10_max"), "credit_cap": DEF.get("credit_cap"),
                 "credit_d20": DEF.get("credit_d20"), "lit_days": hist, "defense_asof": DEF.get("asOf")},
       "note": "検証は米国ETFの円換算で代用・手数料税なし。欧州銀の金融機関基準は検証に含まない（画面の判定には含む）"}
# --- 通知 ---
fp = os.path.join(P, "robopro_unified.json")
try: old = json.load(open(fp, encoding="utf-8"))
except Exception: old = {}
prev = (old.get("state") or {}).get("frac"); last_m = (old.get("state") or {}).get("month")
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))); cm = now.strftime("%Y-%m")
A = J["alloc"][-1]; sw = sum(A["w"])
ETF = [[["1655 米国株", 1]], [["1321 日経225", .21], ["486A 欧州株(買い足し)", .79]], [["1658 新興国株(買い足し)", 1]], [["1486 米国債", 1]], [["2258 ハイイールド債(買い足し)", 1]], [["1566 新興国債(買い足し)", 1]], [["1659 米国リート(買い足し)", 1]], [["1540 純金", 1]]]
def plan(f):
    L = [f"持つ {round(f*100)}%・現金 {round((1-f)*100)}%"]
    for i, g in enumerate(ETF):
        for nm, sh in g:
            v = A["w"][i] / sw * sh * f * 100
            if v >= 0.05: L.append(f"{nm} {v:.1f}%")
    L.append(f"円の現金 {(1-f)*100:.1f}%"); return "\n".join(L)
ev_ = list(old.get("events") or []); title = None
if prev is not None and abs(fr - prev) > 1e-9:
    title = ("【緊急リバランス】暴落の合図" if fr < prev else "【戻しのリバランス】合図が解除") + f" 持つ {round(prev*100)}%→{round(fr*100)}%"
    body = plan(fr) + "\n1632・1657・1671・1343・2510は配分に入らないため売却して現金\n金額は判定タブで総額を入れて確認"
    ev_.append({"at": now.isoformat(timespec="minutes"), "kind": "緊急" if fr < prev else "戻し", "from": prev, "to": fr})
elif last_m is not None and last_m != cm:
    title = f"【月末リバランス】{int(cm[5:])}月 持つ {round(fr*100)}%"
    body = f"FOLIO配分（{A['from']}変更分）\n" + plan(fr)
    ev_.append({"at": now.isoformat(timespec="minutes"), "kind": "月末", "from": prev, "to": fr})
Tp = os.environ.get("NTFY_TOPIC")
if title and Tp:
    q = urllib.parse.urlencode({"title": title, "priority": "5" if "緊急" in title else "3", "click": "https://dai0093.github.io/kabu00931/signals.html#robo"})
    try: ntfy_once.urlopen(urllib.request.Request(f"https://ntfy.sh/{Tp}?{q}", data=body.encode("utf-8"), method="POST"), timeout=30)
    except Exception as e: print("通知失敗", e)
out["state"] = {"frac": fr, "month": cm, "at": now.isoformat(timespec="minutes")}; out["events"] = ev_[-30:]
json.dump(out, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1)[:1500])
