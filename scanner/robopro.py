"""FOLIO（ROBOPRO）配分＋現金判定（2026-12-09に規則を固定）。
8資産の代理ETF（円換算）で月次の均等リターンを計算し、data/robopro.json の live と history を更新する。
規則：前月の8資産均等リターン > +3.0% → 翌月は100%現金。それ以外はFOLIOの公表配分。"""
import sys as _s2,os as _o2;_s2.path.insert(0,_o2.path.dirname(_o2.path.abspath(__file__)));import yf_fix  # Yahooの日足の欠けを補う
import json, os, datetime as dt
import yfinance as yf

P = os.path.join(os.path.dirname(__file__), "..", "data", "robopro.json")
ETF = [["VTI"], ["VEA"], ["VWO"], ["AGG"], ["HYG"], ["EMB"], ["VNQ"], ["GLD", "IAU"]]  # 金は2本の平均
JST = dt.timezone(dt.timedelta(hours=9))


def main():
    J = json.load(open(P, encoding="utf-8"))
    th = J["rule"]["threshold"]
    tick = sorted({t for g in ETF for t in g}) + ["JPY=X"]
    raw = yf.download(tick, start="2026-10-01", auto_adjust=True, progress=False, threads=False)["Close"].ffill().dropna()  # 2026-12-19：database is locked 対策
    yen = raw[[t for t in tick if t != "JPY=X"]].mul(raw["JPY=X"], axis=0)
    me = yen.groupby(yen.index.to_period("M")).last()  # 月末値
    now = dt.datetime.now(JST)
    cur = now.strftime("%Y-%m")

    def ew(a, b):  # 区間 a→b の8資産均等リターン（%）
        r = []
        for g in ETF:
            r.append(sum(b[t] / a[t] - 1 for t in g) / len(g))
        return round(sum(r) / 8 * 100, 2), [round(x * 100, 2) for x in r]

    H = {h["m"]: h for h in J["history"]}
    per = list(me.index)
    for i in range(1, len(per)):
        m = str(per[i])
        if m == cur:
            continue  # 月中は確定値にしない
        v, _ = ew(me.iloc[i - 1], me.iloc[i])
        h = H.setdefault(m, {"m": m, "robo": None})
        h["ew_etf"] = v
        if m >= "2026-12":
            h["ew"] = v  # 規則固定後の月はETF値で判定
    hist = sorted(H.values(), key=lambda h: h["m"])
    for k in range(1, len(hist)):
        if hist[k]["m"] >= "2026-12":
            hist[k]["prev_ew"] = hist[k - 1].get("ew")
    J["history"] = hist
    # 今月の判定
    prev = [h for h in hist if h["m"] < cur and h.get("ew") is not None]
    pe = prev[-1] if prev else None
    mtd, parts = ew(me.iloc[-2], yen.iloc[-1]) if str(per[-1]) == cur and len(per) > 1 else (None, None)
    J["live"] = {"month": cur, "basis_month": pe and pe["m"], "basis_ew": pe and pe["ew"],
                 "cash": bool(pe and pe["ew"] > th), "mtd_ew": mtd, "mtd_parts": parts,
                 "asof": str(yen.index[-1].date()),
                 "usdjpy": round(float(raw["JPY=X"].iloc[-1]), 2),
                 "px_usd": {t: round(float(raw[t].iloc[-1]), 2) for t in tick if t != "JPY=X"}}
    # 東証ETFの終値（配分ツールの口数計算用）
    jp = ["1655", "1321", "486A", "1658", "1486", "2258", "1566", "1659", "1540"]  # 2026-12-11 登録済みETF（1655・1321・1486・1540）を優先
    pxj = {}
    for c in jp:
        try:
            h = yf.Ticker(c + ".T").history(period="10d")["Close"].dropna()
            if len(h):
                pxj[c] = {"px": round(float(h.iloc[-1]), 1), "asof": str(h.index[-1].date())}
        except Exception as e:
            print("jp", c, e)
    J["live"]["px_jp"] = pxj
    J["updatedAt"] = now.isoformat(timespec="seconds")
    json.dump(J, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(J["live"])


if __name__ == "__main__":
    main()
