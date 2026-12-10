"""下値の線（本番）：前日の引け後に翌営業日の線（始値からの％）を固定→始値が出たら円に直す→引け後に採点。data/openlines.json
後出しを防ぐ決まり：固定した％は書き換えない。9時より後に固定した日は表示だけして採点に入れない。方向（上がる・下がる）は予測しない。"""
import json, os, sys
from datetime import datetime, timedelta, timezone
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from openlines_core import CODES, N, table, quant
JST = timezone(timedelta(hours=9)); F = "data/openlines.json"
def ld(f):
    try: return json.load(open(f, encoding="utf-8"))
    except Exception: return None
def is_bd(d):
    import jpholiday
    return d.weekday() < 5 and not jpholiday.is_holiday(d) and not (d.month == 12 and d.day == 31) and not (d.month == 1 and d.day <= 3)
def step(d, s):
    d += timedelta(days=s)
    while not is_bd(d): d += timedelta(days=s)
    return d
def run(J, T, now, check):
    J = J or {"log": []}; today = now.date(); closed = now.hour >= 16; hm = now.hour * 60 + now.minute; err = []
    done = today if is_bd(today) and closed else step(today, -1)        # 四本値が確定している最後の営業日
    target = step(done, 1)                                              # 線を出す日
    T = {c: t[~t.index.duplicated(keep="last")] for c, t in T.items()}
    # 1 採点：固定済みで、四本値が確定した日
    for r in J["log"]:
        if r.get("low") is not None or r["d"] > str(done): continue
        t = T.get(r["c"]); k = pd.Timestamp(r["d"])
        if t is None or k not in t.index: err.append(f"{CODES[r['c']]} {r['d']} の四本値が無く採点待ち"); continue
        x = t.loc[k]; r.update(open=float(x["open"]), low=float(x["low"]), drop=round(float(x["drop"]), 2))
        r["in50"] = bool(x["drop"] <= r["p50"]); r["in80"] = bool(x["drop"] <= r["p80"])
    # 2 固定：target の線。確定した日までの四本値だけを使う
    fin = {c: t[t.index <= pd.Timestamp(done)] for c, t in T.items()}; q = quant(fin, pd.Timestamp(target)); have = {(r["d"], r["c"]) for r in J["log"]}
    for c in CODES:
        if (str(target), c) in have: continue
        if not (check.get(c) or {}).get("ok"): err.append(f"{CODES[c]} は検証に合格していないため出さない"); continue
        t = fin.get(c)
        if t is None or not len(t) or t.index[-1] != pd.Timestamp(done): err.append(f"{CODES[c]} は {done} の四本値が未取得のため線を出せない"); continue
        tail = t["drop"].tail(N)
        if q is None or len(tail) < N: err.append(f"{CODES[c]} は日数不足"); continue
        b = float(tail.mean())
        if b <= 0: err.append(f"{CODES[c]} は値動きが無く計算できない"); continue
        late = today > target or (today == target and hm >= 540)
        J["log"].append({"d": str(target), "c": c, "base": round(b, 3), "q50": round(q[0], 3), "q80": round(q[1], 3), "p50": round(b * q[0], 2), "p80": round(b * q[1], 2), "at": now.isoformat(timespec="minutes"), "late": late})
    # 3 表示：当日の始値・安値（取引中は途中の値）
    S = []
    for c in CODES:
        r = next((r for r in J["log"] if r["d"] == str(target) and r["c"] == c), None)
        if not r: continue
        s = {"code": c, "name": CODES[c], **{k: r[k] for k in ("base", "q50", "q80", "p50", "p80", "late")}}; t = T.get(c); k = pd.Timestamp(target)
        if target == today and t is not None and k in t.index:
            x = t.loc[k]; o = float(x["open"]); s.update(open=o, low=float(x["low"]), price=float(x["close"]), l50=round(o * (1 - r["p50"] / 100)), l80=round(o * (1 - r["p80"] / 100)))
        S.append(s)
    J["log"] = J["log"][-4000:]
    sc = [r for r in J["log"] if not r["late"] and r.get("low") is not None]
    def rate(a): return {"n": len(a), "days": len({r["d"] for r in a}), "in50": sum(r["in50"] for r in a), "in80": sum(r["in80"] for r in a)}
    last = max((r["d"] for r in sc), default=None)
    J.update(updatedAt=now.isoformat(timespec="minutes"), date=str(target), stocks=S, score=rate(sc), last={"d": last, **rate([r for r in sc if r["d"] == last]), "miss": [CODES[r["c"]] for r in sc if r["d"] == last and not r["in80"]]} if last else None, errors=err)
    return J
if __name__ == "__main__":
    import yfinance as yf
    T = {}
    for c in CODES:
        try:
            d = yf.download(f"{c}.T", period="2y", progress=False, auto_adjust=False); d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
            d.index = pd.to_datetime(d.index).tz_localize(None).normalize()
            if len(d): T[c] = table(d)
        except Exception as e: print(c, "取得失敗", e)
    old = ld(F)
    if os.path.exists(F) and old is None: sys.exit("openlines.json が読めない（記録を消さないため中止）")
    J = run(old, T, datetime.now(JST), ld("data/openlines_check.json") or {})
    tmp = F + ".tmp"; json.dump(J, open(tmp, "w", encoding="utf-8"), ensure_ascii=False); os.replace(tmp, F)
    print(J["date"], J["score"], J["errors"]); [print(s) for s in J["stocks"]]
