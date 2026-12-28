"""業種別ランキング：TOPIX-17業種ETF（NEXT FUNDS 1617〜1633）の騰落率を、1日・1週・1か月・3か月・6か月・1年で集計し順位を付ける。data/sector_rank.json
業種は東証の17区分（33業種だとスマホで長すぎるため）。比較用にTOPIX（1306）も付ける。
各業種の値はETF1本の終値（中身はTOPIX-17指数に連動する時価総額加重。個別銘柄の平均ではない）。
AI関連はどの業種にも散らばっているため、別に「個別銘柄の単純平均」を計算して比較欄に出す（ETFではない）。期間は営業日数で数える（1週=5、1か月=21、3か月=63、6か月=126、1年=245）"""
import json, os
from datetime import datetime, timedelta, timezone
import pandas as pd, yfinance as yf
S = {"1617": "食品", "1618": "エネルギー資源", "1619": "建設・資材", "1620": "素材・化学", "1621": "医薬品", "1622": "自動車・輸送機", "1623": "鉄鋼・非鉄", "1624": "機械",
     "1625": "電機・精密", "1626": "情報通信・サービス他", "1627": "電力・ガス", "1628": "運輸・物流", "1629": "商社・卸売", "1630": "小売", "1631": "銀行", "1632": "金融（除く銀行）", "1633": "不動産"}
# 業種ETFの中身（野村アセット月次レポートの組入上位。AI関連の比率を表示するため。日付は資料の基準日）
COMP = {"1623": {"asof": "2026-10末", "top": [["フジクラ", 20.9, 1], ["住友電気工業", 18.3, 1], ["日本製鉄", 12.4, 0], ["住友金属鉱山", 7.1, 0], ["JX金属", 7.0, 1], ["古河電気工業", 6.9, 1], ["三井金属", 4.1, 1], ["JFE HD", 4.0, 0], ["神戸製鋼所", 3.0, 0], ["三菱マテリアル", 2.1, 0]]},
        "1625": {"asof": "2026-07末", "top": [["日立製作所", 10.6, 0], ["ソニーG", 10.0, 0], ["東京エレクトロン", 9.2, 1], ["アドバンテスト", 7.7, 1], ["キーエンス", 6.4, 0], ["村田製作所", 5.6, 0], ["三菱電機", 5.2, 0], ["パナソニックHD", 4.0, 0], ["HOYA", 3.7, 0], ["ファナック", 2.7, 0]]}}
# AI関連の個別銘柄がどの業種に入っているか（東証33業種→17業種）
AIIN = {"1625": "キオクシア・アドバンテスト・イビデン・東京エレクトロン・レーザーテック・SCREEN・ソシオネクスト", "1623": "フジクラ・住友電工・古河電工・JX金属・三井金属",
        "1624": "ディスコ", "1626": "ソフトバンクG", "1619": "SUMCO（金属製品）"}
# 比較用：個別銘柄の単純平均（各銘柄の騰落率を足して銘柄数で割る。ETFではない）
BASK = [("ai", "AI関連14銘柄の平均", {"285A": "キオクシア", "6857": "アドバンテスト", "4062": "イビデン", "8035": "東京エレクトロン", "6146": "ディスコ", "6920": "レーザーテック", "7735": "SCREEN", "6526": "ソシオネクスト", "3436": "SUMCO", "5803": "フジクラ", "5802": "住友電工", "5801": "古河電工", "5016": "JX金属", "9984": "ソフトバンクG"}),
        ("nfai", "鉄鋼・非鉄のうち電線・AI素材5銘柄の平均", {"5803": "フジクラ", "5802": "住友電工", "5801": "古河電工", "5016": "JX金属", "5706": "三井金属"}),
        ("nfst", "鉄鋼・非鉄のうち鉄鋼・資源5銘柄の平均", {"5401": "日本製鉄", "5713": "住友金属鉱山", "5411": "JFE HD", "5406": "神戸製鋼所", "5711": "三菱マテリアル"})]
# 半導体のテーマETF（17業種とは別枠。順位には入れない）
THEME = {"200A": ["日経半導体株ETF（野村）", "日経半導体株指数・30銘柄・キオクシア約36%（2026-06末）"],
         "2644": ["半導体関連-日本株式ETF（グローバルX）", "FactSet Japan Semiconductor・キオクシアなし、東京エレクトロン約11%（2026-06末）"],
         "282A": ["日本の半導体10銘柄ETF", "代表的な半導体関連10銘柄に集中"],
         "2243": ["米国半導体ETF（グローバルX・円建て）", "SOX指数連動（米国株）"]}
P = [("d1", "1日", 1), ("w1", "1週", 5), ("m1", "1か月", 21), ("m3", "3か月", 63), ("m6", "6か月", 126), ("y1", "1年", 245)]
IND = sorted({c for _, _, m in BASK for c in m} | set(THEME))
X = yf.download([f"{c}.T" for c in S] + ["1306.T"] + [f"{c}.T" for c in IND], period="2y", auto_adjust=True, progress=False)["Close"]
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
    r = {"code": c, "name": n, "kind": "etf", "ai": AIIN.get(c), "comp": COMP.get(c), "last": round(float(s.iloc[-1]), 1), "date": str(s.index[-1].date())}
    for k, _, d in P: r[k] = round((float(s.iloc[-1]) / float(s.iloc[-1 - d]) - 1) * 100, 2) if len(s) > d else None
    rows.append(r)
    if len(s) > 245:  # 1年前（245営業日前）を0%とした推移（グラフ用）
        b = s.iloc[-246:]; ser[c] = [round((float(v) / float(b.iloc[0]) - 1) * 100, 2) for v in b]
        if c == "1306" or dates is None: dates = [str(d.date()) for d in b.index]
newest = max(r["date"] for r in rows)
def clean(s):
    s = s.dropna(); s = s[s > 0]; m = s.rolling(5, center=True, min_periods=3).median(); return s[(s / m - 1).abs() <= 0.25]
theme = []
for c, (n, note) in THEME.items():
    x = X.get(f"{c}.T"); x = clean(x) if x is not None else None
    if x is None or len(x) < 30: err.append(f"{n}（{c}）のデータが取れない"); continue
    t = {"code": c, "name": n, "kind": "theme", "note": note, "date": str(x.index[-1].date())}
    for k, _, d in P: t[k] = round((float(x.iloc[-1]) / float(x.iloc[-1 - d]) - 1) * 100, 2) if len(x) > d else None
    if t["date"] != newest: err.append(f"{n}（{c}）の値が {t['date']} のまま")
    theme.append(t)
bask = []
for key, n, mem in BASK:
    b = {"code": key, "name": n, "kind": "avg", "members": list(mem.values()), "n": {}, "each": {}}
    for k, _, d in P:
        v = []
        for c, nm in mem.items():
            x = X.get(f"{c}.T"); x = clean(x) if x is not None else None
            if x is None or len(x) <= d or str(x.index[-1].date()) != newest: continue
            q = (float(x.iloc[-1]) / float(x.iloc[-1 - d]) - 1) * 100; v.append(q); b["each"].setdefault(nm, {})[k] = round(q, 2)
        b[k] = round(sum(v) / len(v), 2) if v else None; b["n"][k] = len(v)
    miss = [nm for c, nm in mem.items() if nm not in b["each"]]
    if miss: err.append(f"{n}：{'・'.join(miss)} の値が取れず平均から除外")
    bask.append(b)
for r in rows:
    if r["date"] != newest: err.append(f"{r['name']} の値が {r['date']} のまま（取引が少ないETF）")
J = {"updatedAt": datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="minutes"), "date": newest, "periods": [[k, l] for k, l, _ in P], "rows": rows, "baskets": bask, "theme": theme, "errors": err, "dates": dates, "series": ser}
tmp = "data/sector_rank.json.tmp"; json.dump(J, open(tmp, "w", encoding="utf-8"), ensure_ascii=False); os.replace(tmp, "data/sector_rank.json")
print(newest, len(rows), err)
