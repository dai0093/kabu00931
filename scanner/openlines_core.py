"""下値の線：寄り付き時点で「その日の安値がどこまであり得るか」を2本の線で出す計算（検証と本番で同じものを使う）。
基準幅＝直近10営業日の（始値→安値の下落率）の平均。比＝その日の下落率÷基準幅。
線＝始値×（1−基準幅×比の分位点）。分位点は、その日より前の直近250営業日・全対象銘柄の比から取る（当日の値は使わない）。"""
import pandas as pd
CODES = {"6857": "アドバンテスト", "285A": "キオクシア", "4062": "イビデン", "8035": "東京エレクトロン", "6146": "ディスコ", "6920": "レーザーテック", "9984": "ソフトバンクG"}
N, WIN, MIN = 10, 250, 100  # 平均の日数・分位点に使う営業日数・最低件数
def table(d):
    """四本値(Open/High/Low/Close) → 日ごとの下落率・基準幅（前日までの10日平均）・比"""
    d = d[["Open", "High", "Low", "Close"]].dropna(); d = d[(d > 0).all(axis=1)]
    drop = (1 - d["Low"] / d["Open"]).clip(lower=0) * 100
    x = pd.DataFrame({"open": d["Open"], "low": d["Low"], "close": d["Close"], "gap": (d["Open"] / d["Close"].shift(1) - 1) * 100, "drop": drop, "base": drop.rolling(N).mean().shift(1)})
    x["ratio"] = (x["drop"] / x["base"]).where(x["base"] > 0)
    return x
def quant(tabs, day):
    """day より前の直近250営業日の比（全銘柄）→ (50%点, 80%点, 件数)"""
    a = pd.concat([t["ratio"] for t in tabs.values()]).dropna(); a = a[a.index < day]
    ds = sorted(a.index.unique())[-WIN:]
    if not ds: return None
    a = a[a.index >= ds[0]]
    return (float(a.quantile(.5)), float(a.quantile(.8)), len(a)) if len(a) >= MIN else None
