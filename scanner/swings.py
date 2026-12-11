"""振幅の定理（本番）：日足から転換点を機械的に決め、定理1〜4の予測を固定して毎日採点する。data/swings.json
後出しを防ぐ決まり：2026-12-11 以降に条件がそろった予測は「本番」として記録し、固定した価格は書き換えない（結果の欄だけ埋める）。
それより前の分は、同じ計算を過去の日足に当てた「過去検証」（その日までの値だけで予測し、その後の値で採点）。
表示する4銘柄は定理を作るときに見た銘柄。残りは見ていない銘柄で、定理の当てはまりを確かめるために採点だけに使う。"""
import json, math, os, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(__file__))
from swings_core import TH, CLAIMS, zigzag, predictions, judge, laplace
JST = timezone(timedelta(hours=9)); F = "data/swings.json"; START = "2026-12-11"
MAIN = {"285A": "キオクシア", "5803": "フジクラ", "4062": "イビデン", "6857": "アドバンテスト"}
OTHER = {"8035": "東京エレクトロン", "6146": "ディスコ", "6920": "レーザーテック", "9984": "ソフトバンクG", "5801": "古河電工",
         "6526": "ソシオネクスト", "3436": "SUMCO", "5016": "JX金属", "7735": "SCREEN"}
NAMES = {**MAIN, **OTHER}


def ld(f):
    try: return json.load(open(f, encoding="utf-8"))
    except Exception: return None


def stat(a):
    n = len(a); s = sum(1 for x in a if x["res"] == "hit")
    return {"n": n, "s": s, "conf": round(laplace(s, n), 3)}


def state(code, rows, piv, ext, preds):
    """表示用：今の局面と、価格の線"""
    d, h, l, c = rows[-1]
    st = {"code": code, "name": MAIN[code], "date": d, "close": c,
          "piv": [{"d": p["d"], "p": p["p"], "t": p["t"]} for p in piv[-5:]], "ext": ext, "lines": [], "pending": []}
    st["done"] = [{"k": p["k"], "res": p["res"], "rd": p["rd"], "lvl": p["lvl"]} for p in preds if p["res"] and p["i"] == len(piv) - 1]
    for p in preds:
        if p["res"] is None:
            st["pending"].append({k: p[k] for k in ("k", "fix", "lvl", "note")} | ({"top": round(p["top"], 1)} if "top" in p else {}))
    if len(piv) >= 2 and piv[-1]["t"] == "H":
        H, L = piv[-1]["p"], piv[-2]["p"]; U = math.log(H / L)
        cur = math.log(H / min(c, ext["p"])) / U if ext else math.log(H / c) / U
        st["leg"] = {"from": H, "fromd": piv[-1]["d"], "low": L, "U": round(U, 4), "k_now": round(cur, 3), "k_close": round(math.log(H / c) / U, 3),
                     "lv": {str(k): round(H * math.exp(-k * U)) for k in (0.49, 0.57, 0.65, 1.0)}}
        ok = any(x["k"] == "T3a" and x["i"] == len(piv) - 1 for x in preds)
        st["phase"] = "戻りのあとの押し" if ok else "下げの途中"
        if not ok: st["leg"]["why"] = (f"戻り幅 {U:.3f} が小さく（θ÷U＝{TH / U:.2f}＞0.49）、山の確定と同時に押しの帯を通り過ぎるため定理3の対象外" if TH / U > 0.49 else "直前の下げが破断（r＞1）ではないため定理3の対象外")
    elif len(piv) >= 2:
        L, H = piv[-1]["p"], piv[-2]["p"]; D = math.log(H / L)
        st["leg"] = {"from": L, "fromd": piv[-1]["d"], "high": H, "D": round(D, 4), "rho_now": round(math.log(max(c, ext["p"] if ext else c) / L) / D, 3)}
        st["phase"] = "戻りの途中"
    return st


def run(J, T, now):
    J = J or {}; err = []; hist = []; S = []
    live = {(x["c"], x["k"], x["fix"]): x for x in J.get("live", [])}
    for code, df in T.items():
        rows = [(str(i.date()), float(r["High"]), float(r["Low"]), float(r["Close"])) for i, r in df.iterrows()]
        if len(rows) < 60: err.append(f"{NAMES[code]} は日数不足"); continue
        piv, ext = zigzag(rows)
        P = predictions(piv)
        for p in P:
            p["res"], p["rd"] = judge(p, piv, rows); p["c"] = code
            row = {"c": code, "k": p["k"], "fix": p["fix"], "lvl": p["lvl"], "note": p["note"], "res": p["res"], "rd": p["rd"], "grp": "main" if code in MAIN else "other"}
            if p["fix"] >= START:
                key = (code, p["k"], p["fix"]); old = live.get(key)
                if old is None: live[key] = {**row, "at": now.isoformat(timespec="minutes")}
                elif old["res"] is None and p["res"] is not None: old.update(res=p["res"], rd=p["rd"])
            else: hist.append(row)
        if code in MAIN: S.append(state(code, rows, piv, ext, P))
    for c in NAMES:
        if c not in T: err.append(f"{NAMES[c]} の日足が取れない")
    L = sorted(live.values(), key=lambda x: (x["fix"], x["c"], x["k"]))
    claims = {}
    for k, nm in CLAIMS.items():
        h = [x for x in hist if x["k"] == k and x["res"]]; lv = [x for x in L if x["k"] == k and x["res"]]
        claims[k] = {"name": nm, "all": stat(h + lv), "main": stat([x for x in h + lv if x["grp"] == "main"]),
                     "other": stat([x for x in h + lv if x["grp"] == "other"]), "live": stat(lv)}
    S.sort(key=lambda s: list(MAIN).index(s["code"]))
    return {"updatedAt": now.isoformat(timespec="minutes"), "th": TH, "start": START, "claims": claims, "stocks": S,
            "live": L[-400:], "recent": sorted([x for x in hist if x["res"]], key=lambda x: x["rd"])[-40:], "errors": err}


if __name__ == "__main__":
    import pandas as pd, yfinance as yf
    T = {}
    for c in NAMES:
        try:
            d = yf.download(f"{c}.T", period="2y", progress=False, auto_adjust=False); d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
            d.index = pd.to_datetime(d.index).tz_localize(None).normalize(); d = d[~d.index.duplicated(keep="last")]
            d = d[["High", "Low", "Close"]].dropna(); d = d[(d > 0).all(axis=1)]
            if len(d): T[c] = d
        except Exception as e: print(c, "取得失敗", e)
    old = ld(F)
    if os.path.exists(F) and old is None: sys.exit("swings.json が読めない（記録を消さないため中止）")
    J = run(old, T, datetime.now(JST))
    tmp = F + ".tmp"; json.dump(J, open(tmp, "w", encoding="utf-8"), ensure_ascii=False); os.replace(tmp, F)
    for k, v in J["claims"].items(): print(k, v)
    for s in J["stocks"]: print(s["name"], s.get("phase"), s.get("leg"), s["pending"])
    print(J["errors"])
