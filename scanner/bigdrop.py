"""大幅安の確率（本番）：米国の引け後〜9:00に、今日の終値が前日比−5%以下になる確率を固定→引け後に採点。data/bigdrop.json
後出しを防ぐ決まり：固定した確率は書き換えない。9時以降に出した日は採点に入れない。検証136に合格した銘柄だけ確率を出し、不合格は理由を出す。"""
import sys as _s2,os as _o2;_s2.path.insert(0,_o2.path.dirname(_o2.path.abspath(__file__)));import yf_fix  # Yahooの日足の欠けを補う
import sys as _s,os as _o;_s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)));import ntfy_once
import json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from openlines_core import CODES
from openlines import is_bd, step, ld
from bigdrop_core import BIG, TH, feats, walk
JST = timezone(timedelta(hours=9)); F = "data/bigdrop.json"; OPEN = 540
def us_last(now):
    """いま確定しているはずの、最後の米国の営業日（引け16:00から15分後以降）"""
    import holidays
    from zoneinfo import ZoneInfo
    u = now.astimezone(ZoneInfo("America/New_York")); d = u.date() if u.hour * 60 + u.minute >= 975 else u.date() - timedelta(days=1)
    H = holidays.financial_holidays("NYSE", years=[d.year - 1, d.year, d.year + 1])
    while d.weekday() >= 5 or d in H: d -= timedelta(days=1)
    return d
def trust(sc):
    """見逃し3日連続、または警報10件以上で的中20%未満なら『低』。低い間は通知しない"""
    by = {}
    for r in sc:
        if r["big"]: by.setdefault(r["d"], []).append(r["alert"])
    days = [any(by[d]) for d in sorted(by)]; al = [r for r in sc if r["alert"]][-30:]; miss3 = len(days) >= 3 and not any(days[-3:])
    poor = len(al) >= 10 and sum(r["big"] for r in al) / len(al) < TH
    return {"state": "低" if miss3 or poor else ("未判定" if len(days) < 3 and len(al) < 10 else "中"), "why": "大幅安の日の見逃しが3回続いた" if miss3 else "警報の的中率が20%未満" if poor else ""}
def run(J, C, sox, now, us, check):
    J = J or {"log": []}; today = now.date(); hm = now.hour * 60 + now.minute; err = []
    done = today if is_bd(today) and now.hour >= 16 else step(today, -1)
    C = {c: x[~x.index.duplicated(keep="last")].dropna() for c, x in C.items()}
    for r in J["log"]:                                               # 1 採点
        if r.get("ret") is not None or r["d"] > str(done): continue
        x = C.get(r["c"]); k = pd.Timestamp(r["d"])
        if x is None or k not in x.index or x.index.get_loc(k) == 0: err.append(f"{CODES[r['c']]} {r['d']} の終値が無く採点待ち"); continue
        i = x.index.get_loc(k); v = float(x.iloc[i] / x.iloc[i - 1] - 1); r["ret"] = round(v * 100, 2); r["big"] = bool(v <= BIG)
    if is_bd(today) and hm < 930 and not any(r["d"] == str(today) for r in J["log"]):   # 2 固定（1日1回だけ）
        prev = step(today, -1); T = pd.Timestamp(today); u = sox.dropna(); u = u[u.index <= pd.Timestamp(us)]
        bad = [CODES[c] for c in CODES if c not in C or not len(C[c][C[c].index < T]) or C[c][C[c].index < T].index[-1] != pd.Timestamp(prev)]
        if hm < 375: pass                                            # 冬時間の米国の引けは6:00。6:15より前は固定しない
        elif not len(u) or u.index[-1] != pd.Timestamp(us): err.append(f"前夜（{us}）のSOXが未取得のため、確率を出していない")
        elif bad: err.append(f"{prev} の終値が未取得のため、確率を出していない：{'、'.join(bad)}")
        else:
            L = []
            for c in CODES:
                x = C[c][C[c].index < T]; f = feats(pd.concat([x, pd.Series([x.iloc[-1]], index=[T])]), u); f.loc[T, "ret"] = np.nan; L.append(f.assign(c=c))
            W = walk(pd.concat(L).reset_index(names="d")); W = W[W.d == T].set_index("c")
            for c in CODES:
                if not (check.get(c) or {}).get("ok"): continue
                if c not in W.index or pd.isna(W.p[c]): err.append(f"{CODES[c]} は計算できない"); continue
                w = W.loc[c]; p = float(w.p); J["log"].append({"d": str(today), "c": c, "p": round(p * 100, 1), "k": int(w.k), "n": int(w.n), "sox": round(float(w.sox) * 100, 2), "vol": round(float(w.vol) * 100, 2), "alert": bool(p >= TH), "at": now.isoformat(timespec="minutes"), "late": hm >= OPEN})
    J["log"] = J["log"][-4000:]; day = max((r["d"] for r in J["log"]), default=None)
    S = [{"code": r["c"], "name": CODES[r["c"]], **{k: r[k] for k in ("p", "k", "n", "sox", "vol", "alert", "late")}} for r in J["log"] if r["d"] == day]
    ng = []
    for c in CODES:
        k = check.get(c) or {}
        if k.get("ok"): continue
        f, l = k.get("first") or {}, k.get("last") or {}; ng.append({"code": c, "name": CODES[c], "why": f"検証に不合格（警報の的中：前半{f.get('hits', '—')}/{f.get('alerts', '—')}回・後半{l.get('hits', '—')}/{l.get('alerts', '—')}回）"})
    sc = [r for r in J["log"] if not r["late"] and r.get("ret") is not None]; al = [r for r in sc if r["alert"]]; b = [r for r in sc if r["big"]]
    P = [k for k in check.values() if k.get("ok")]
    J.update(updatedAt=now.isoformat(timespec="minutes"), date=day, stocks=S, ng=ng, errors=err, trust=trust(sc),
             score={"days": len({r["d"] for r in sc}), "alerts": len(al), "hits": sum(r["big"] for r in al), "big": len(b), "miss": sum(not r["alert"] for r in b)},
             past={"alerts": sum(k["alerts"] for k in P), "hits": sum(k["hits"] for k in P), "big": sum(k["big"] for k in P), "miss": sum(k["miss"] for k in P)})
    return J
def message(J, now):
    """今日の分を9時前に固定し、警報があり、信頼性が低くなく、まだ送っていない時だけ文面を返す"""
    a = [s for s in J["stocks"] if s["alert"] and not s["late"]]
    if J["date"] != str(now.date()) or J.get("sent") == J["date"] or not a or J["trust"]["state"] == "低" or now.hour >= 9: return None
    q = J["past"]; return "今日、前日比−5%以上下げる確率\n" + "\n".join(f"・{s['name']} {s['p']:.0f}%" for s in a) + f"\n前夜のSOX {a[0]['sox']:+.1f}%\n検証では警報{q['alerts']}回のうち的中{q['hits']}回。大幅安{q['big']}回のうち{q['miss']}回は見逃し"
if __name__ == "__main__":
    import yfinance as yf
    now = datetime.now(JST); old = ld(F)
    if os.path.exists(F) and old is None: sys.exit("bigdrop.json が読めない（記録を消さないため中止）")
    td = now.date(); dn = td if is_bd(td) and now.hour >= 16 else step(td, -1)
    if old and not old.get("errors") and (any(r["d"] == str(td) for r in old["log"]) or not is_bd(td) or now.hour * 60 + now.minute >= 930) and not any(r.get("ret") is None and r["d"] <= str(dn) for r in old["log"]):
        print("固定済み・採点済みのため何もしない"); sys.exit(0)
    def g(t):
        d = yf.download(t, period="12y", progress=False, auto_adjust=False)["Close"].squeeze().dropna(); d.index = pd.to_datetime(d.index).tz_localize(None).normalize(); return d
    C = {}
    for c in CODES:
        try: C[c] = g(c + ".T")
        except Exception as e: print(c, "取得失敗", e)
    J = run(old, C, g("^SOX"), now, us_last(now), ld("data/bigdrop_check.json") or {}); m = message(J, now); T = os.environ.get("NTFY_TOPIC", "")
    if m and T:
        try:
            q = urllib.parse.urlencode({"title": "⚠️大幅安の警報", "priority": "4"}); ntfy_once.urlopen(urllib.request.Request(f"https://ntfy.sh/{T}?{q}", data=m.encode("utf-8"), method="POST"), timeout=30); J["sent"] = J["date"]
        except Exception as e: print("通知失敗", e)
    tmp = F + ".tmp"; json.dump(J, open(tmp, "w", encoding="utf-8"), ensure_ascii=False); os.replace(tmp, F)
    print(J["date"], J["stocks"], J["ng"], J["errors"], J["trust"], J["score"])
