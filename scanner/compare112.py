"""検証112：日経が深く下げている局面（60日高値から−15%以下）で、先行きの確率予測（outlook.py・検証40）の数字は実際と合っているか。
きっかけ（2026-12-12 週次点検）：10/29〜11/12の予測で「20日後に上がっている確率」は平均58%と出たが、実際に上がっていたのは10件中2件（20%）。
「20日以内に−5%」は平均38%と出たが、実際は10件中8件（80%）。件数が少なく1つの下げ局面に偏るので、過去全体で確かめる。

事前に決めた基準（結果を見る前に固定）：
 欠陥あり＝ 深い下げの日に、前半(〜2011)で学習→後半(2012〜)で答え合わせ、の予測平均と実際の発生率が 10ポイント以上ずれ、
            後半で学習→前半で答え合わせ、でも同じ向きに10ポイント以上ずれる。
 直し方の候補（1通りだけ）：深い下げの日だけ、予測確率を学習期間の深い下げの日で較正し直す（ロジスティックの切片・傾きを当て直す）。
 採用＝ 前半で決めた較正で後半のBrier（2乗誤差）が5%以上良くなり、逆向き（後半で決め前半で確かめる）でも良くなる場合だけ。
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression

def dl(t):
    x = yf.download(t, start="1995-01-01", auto_adjust=False, progress=False)
    x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x.index = pd.to_datetime(x.index).tz_localize(None); return x
C = dl("^N225")["Close"].dropna(); cal = C.index
def al(t): return dl(t)["Close"].dropna()
sox, vix, bkx, jpy = al("^SOX"), al("^VIX"), al("^BKX"), al("JPY=X")
def prev(s):
    idx = cal.searchsorted(s.index, side="right"); m = idx < len(cal)
    out = pd.Series(s.values[m], index=cal[idx[m]]); return out[~out.index.duplicated(keep="last")].reindex(cal).ffill()
S, V, B, J = prev(sox), prev(vix), prev(bkx), prev(jpy)
r1 = C.pct_change()
F = pd.DataFrame({
    "nk_dd60": C / C.rolling(60).max() - 1, "nk_dd250": C / C.rolling(250).max() - 1,
    "nk_r5": C.pct_change(5), "nk_r20": C.pct_change(20), "nk_vol20": r1.rolling(20).std() * np.sqrt(252),
    "nk_ma200": C / C.rolling(200).mean() - 1,
    "sox_r1": S.pct_change(), "sox_r5": S.pct_change(5), "sox_r20": S.pct_change(20), "sox_dd60": S / S.rolling(60).max() - 1,
    "vix": V, "vix_r5": V / V.shift(5) - 1, "bk_r5": B.pct_change(5), "bk_dd60": B / B.rolling(60).max() - 1, "jpy_r20": J.pct_change(20)}, index=cal)
def fut_min(h):
    a = C.values; o = np.full(len(a), np.nan)
    for i in range(len(a) - h): o[i] = a[i + 1:i + 1 + h].min() / a[i] - 1
    return pd.Series(o, index=cal)
Y = {"5d_-5": (fut_min(5) <= -0.05), "20d_-5": (fut_min(20) <= -0.05), "20d_-10": (fut_min(20) <= -0.10)}
for k in list(Y): Y[k] = Y[k].astype(float).where(fut_min(int(k.split("d")[0])).notna())
u = C.shift(-20) / C - 1; Y["20d_up"] = (u > 0).astype(float).where(u.notna())
D = F.dropna(); mid = pd.Timestamp("2012-01-01")
def fit(X, y):
    mu, sd = X.mean(), X.std().replace(0, 1); return LogisticRegression(C=0.3, max_iter=2000).fit((X - mu) / sd, y), mu, sd
def pr(m, X): return m[0].predict_proba((X - m[1]) / m[2])[:, 1]
def logit(p): p = np.clip(p, 1e-4, 1 - 1e-4); return np.log(p / (1 - p))
def episodes(idx):
    n, last = 0, None
    for d in idx:
        if last is None or (d - last).days > 30: n += 1
        last = d
    return n

print("=== 検証112：深い下げ（60日高値−15%以下）の日の確率予測の較正 ===")
verdict = {}
for k, y in Y.items():
    d = D.join(y.rename("y")).dropna(); A, Bh = d[d.index < mid], d[d.index >= mid]
    row = {}
    for name, tr, te in (("前半→後半", A, Bh), ("後半→前半", Bh, A)):
        m = fit(tr.drop(columns="y"), tr.y)
        ptr, pte = pr(m, tr.drop(columns="y")), pr(m, te.drop(columns="y"))
        dtr, dte = (tr.nk_dd60 <= -0.15).values, (te.nk_dd60 <= -0.15).values
        gap = pte[dte].mean() - te.y[dte].mean()
        # 候補の直し方：学習期間の深い下げの日だけで切片・傾きを当て直す
        cal_m = LogisticRegression(C=1e6, max_iter=2000).fit(logit(ptr[dtr]).reshape(-1, 1), tr.y[dtr])
        pfix = cal_m.predict_proba(logit(pte[dte]).reshape(-1, 1))[:, 1]
        yt = te.y[dte].values
        b0, b1 = np.mean((pte[dte] - yt) ** 2), np.mean((pfix - yt) ** 2)
        row[name] = dict(gap=gap, b0=b0, b1=b1, n=int(dte.sum()), ep=episodes(te.index[dte]), pred=pte[dte].mean(), act=yt.mean(), fix=pfix.mean(),
                         gap_all=pte[~dte].mean() - te.y[~dte].mean())
        print(f"{k} {name}: 深い下げの日 {row[name]['n']}日（{row[name]['ep']}局面） 予測平均 {row[name]['pred']*100:.0f}% → 実際 {row[name]['act']*100:.0f}%"
              f"（ずれ {gap*100:+.0f}pt。ふだんの日のずれ {row[name]['gap_all']*100:+.0f}pt）  較正し直し後 {row[name]['fix']*100:.0f}%  Brier {b0:.3f}→{b1:.3f}")
    g1, g2 = row["前半→後半"]["gap"], row["後半→前半"]["gap"]
    defect = abs(g1) >= 0.10 and abs(g2) >= 0.10 and np.sign(g1) == np.sign(g2)
    imp1 = row["前半→後半"]["b1"] <= 0.95 * row["前半→後半"]["b0"]; imp2 = row["後半→前半"]["b1"] < row["後半→前半"]["b0"]
    verdict[k] = (defect, defect and imp1 and imp2)
    print(f"   → 欠陥{'あり' if defect else 'なし'}（基準：両方向で同じ向きに10pt以上）／直し方{'採用可' if verdict[k][1] else '不採用'}\n")
print("結論:")
for k, (df_, ok) in verdict.items():
    print(f"  {k}: 深い下げの日のずれ {'予測出来た（ずれが両時期で同じ向き＝欠陥を確認）' if df_ else '予測出来なかった（両時期で揃ったずれは確認できず）'}  直し方 {'採用可' if ok else '不採用'}")
