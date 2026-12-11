"""業種別ランキング：TOPIX-17業種ETF（NEXT FUNDS 1617〜1633）の騰落率を、1日・1週・1か月・3か月・6か月・1年で集計し順位を付ける。data/sector_rank.json
業種は東証の17区分（33業種だとスマホで長すぎるため）。比較用にTOPIX（1306）も付ける。期間は営業日数で数える（1週=5、1か月=21、3か月=63、6か月=126、1年=245）"""
import json, os
from datetime import datetime, timedelta, timezone
import pandas as pd, yfinance as yf
S = {"1617": "食品", "1618": "エネルギー資源", "1619": "建設・資材", "1620": "素材・化学", "1621": "医薬品", "1622": "自動車・輸送機", "1623": "鉄鋼・非鉄", "1624": "機械",
     "1625": "電機・精密", "1626": "情報通信・サービス他", "1627": "電力・ガス", "1628": "運輸・物流", "1629": "商社・卸売", "1630": "小売", "1631": "銀行", "1632": "金融（除く銀行）", "1633": "不動産"}
P = [("d1", "1日", 1), ("w1", "1週", 5), ("m1", "1か月", 21), ("m3", "3か月", 63), ("m6", "6か月", 126), ("y1", "1年", 245)]
X = yf.download([f"{c}.T" for c in S] + ["1306.T"], period="2y", auto_adjust=True, progress=False)["Close"]
X.index = pd.to_datetime(X.index).tz_localize(None)
rows, err = [], []
ser, dates = {}, None
for c, n in list(S.items()) + [("1306", "TOPIX（比較）")]:
    s = X.get(f"{c}.T")
    s = s.dropna() if s is not None else None
    if s is not None:  # 取得元の誤った値（0円や1日だけ飛んだ値）を除く：前後5日の中央値から25%以上離れた日を捨てる
        s = s[s > 0]; m = s.rolling(5, center=True, min_periods=3).median(); bad = (s / m - 1).abs() > 0.25
        if bad.any(): err.append(f"{n}（{c}）の誤った値 {int(bad.sum())}日分を除外"); s = s[~bad]
    if s is None or len(s) < 30: err.append(f"{n}（{c}）のデータが取れない"); continue
    r = {"code": c, "name": n, "last": round(float(s.iloc[-1]), 1), "date": str(s.index[-1].date())}
    for k, _, d in P: r[k] = round((float(s.iloc[-1]) / float(s.iloc[-1 - d]) - 1) * 100, 2) if len(s) > d else None
    rows.append(r)
    if len(s) > 245:  # 1年前（245営業日前）を0%とした推移（グラフ用）
        b = s.iloc[-246:]; ser[c] = [round((float(v) / float(b.iloc[0]) - 1) * 100, 2) for v in b]
        if c == "1306" or dates is None: dates = [str(d.date()) for d in b.index]
newest = max(r["date"] for r in rows)
for r in rows:
    if r["date"] != newest: err.append(f"{r['name']} の値が {r['date']} のまま（取引が少ないETF）")
J = {"updatedAt": datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="minutes"), "date": newest, "periods": [[k, l] for k, l, _ in P], "rows": rows, "errors": err, "dates": dates, "series": ser}
tmp = "data/sector_rank.json.tmp"; json.dump(J, open(tmp, "w", encoding="utf-8"), ensure_ascii=False); os.replace(tmp, "data/sector_rank.json")
print(newest, len(rows), err)
