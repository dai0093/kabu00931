"""Yahooの日足の欠けを直す（全部の判定がここを通る）。import するだけで yfinance.download を包む。
2026-12-24：Yahooの日足に12/22の米国の行が無く、「12/23の前日比」が12/21→12/23の2日分になった（SOX −2.91%、正しくは+1.72%）。
翌日の向きの予測が半導体株を逆向きに出した。→ 日足を取る時、米国の銘柄は直近7日の30分足と照らし、日足に無い取引日（引けまでそろった日）を補う。
東京の銘柄（.T と ^N225）はここでは触らない（日経は公式CSVで補っている）。"""
import pandas as pd
import yfinance as yf
_orig = yf.download
def _us(t): return not (t.endswith(".T") or t in ("^N225", "^TOPX") or t.endswith("=X") or t.endswith("-USD"))
def _bars(tks):
    try:
        h = _orig(tks, period="7d", interval="30m", progress=False, auto_adjust=True, group_by="ticker")
    except Exception as e:
        print("yf_fix：30分足が取れない", e); return {}
    out = {}
    for t in tks:
        try:
            x = h[t] if isinstance(h.columns, pd.MultiIndex) and t in h.columns.get_level_values(0) else h
            x = x.dropna(subset=["Close"]); x.index = x.index.tz_convert("America/New_York")
            for day in sorted({i.date() for i in x.index}):
                w = x[(x.index.date == day) & ((x.index.hour < 16) | ((x.index.hour == 16) & (x.index.minute == 0)))]
                if len(w) and w.index[-1].hour >= 15:
                    out.setdefault(t, {})[pd.Timestamp(day)] = {"Open": float(w["Open"].iloc[0]), "High": float(w["High"].max()), "Low": float(w["Low"].min()),
                                                                 "Close": float(w["Close"].iloc[-1]), "Adj Close": float(w["Close"].iloc[-1]), "Volume": float(w["Volume"].sum())}
        except Exception: pass
    return out
def download(tickers, *a, **k):
    df = _orig(tickers, *a, **k)
    try:
        iv = k.get("interval", "1d")
        if iv not in ("1d", None) or df is None or len(df) == 0: return df
        tks = [tickers] if isinstance(tickers, str) else list(tickers)
        tks = [t.strip() for x in tks for t in str(x).split()]
        us = [t for t in tks if _us(t)]
        if not us: return df
        last = df.index.max()
        if (pd.Timestamp.now() - pd.Timestamp(last).tz_localize(None) if getattr(df.index, "tz", None) else pd.Timestamp.now() - pd.Timestamp(last)).days > 10: return df  # 古い期間だけの取得は触らない
        B = _bars(us); idx = pd.DatetimeIndex(df.index); tz = idx.tz; add = []
        for t, days in B.items():
            for day, row in days.items():
                key = day.tz_localize(tz) if tz is not None else day
                if key in idx:
                    if isinstance(df.columns, pd.MultiIndex):
                        lv = 0 if t in df.columns.get_level_values(0) else 1
                        col = [c for c in df.columns if c[lv] == t]
                        if col and pd.isna(df.loc[key, col[0] if lv else col[0]]) : add.append((t, key, row))
                    continue
                add.append((t, key, row))
        if not add: return df
        for t, key, row in add:
            if key not in df.index: df.loc[key] = float("nan")
            if isinstance(df.columns, pd.MultiIndex):
                for c in df.columns:
                    if t in c:
                        f = c[0] if c[1] == t else c[1]
                        if f in row and pd.isna(df.at[key, c]): df.at[key, c] = row[f]
            else:
                for f, v in row.items():
                    if f in df.columns and pd.isna(df.at[key, f]): df.at[key, f] = v
            print("yf_fix：日足の欠けを30分足で補った", t, key.date() if hasattr(key, "date") else key)
        df = df.sort_index()
    except Exception as e:
        print("yf_fix：補えなかった（元のまま）", e)
    return df
yf.download = download
