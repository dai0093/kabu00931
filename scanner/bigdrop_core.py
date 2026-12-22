"""大幅安の確率：その日の終値が前日比−5%以下になる確率を、寄り付き前の情報だけで出す計算（検証と本番で同じものを使う）。
使う値は2つだけ：①前夜の米SOX（前回の東京の引け以降の米国の終値の変化）②直近20営業日の日々の騰落率のばらつき。
全銘柄をまとめたロジスティック回帰。答えが確定した過去の日だけで学習する。"""
import numpy as np, pandas as pd
BIG, TH, N = -0.05, 0.20, 20   # 大幅安の定義・警報の線・ばらつきの日数
def feats(close, sox):
    """終値の系列とSOXの終値 → 日ごとの sox・vol（どちらも寄り前に確定）と ret（当日の答え）"""
    c = close.dropna(); c = c[c > 0]; r = c.pct_change(); u = sox.dropna()
    j = u.index.searchsorted(c.index, side="left") - 1          # その日より前の、最後の米国の終値
    s = pd.Series(np.where(j >= 0, u.values[np.maximum(j, 0)], np.nan), index=c.index)
    return pd.DataFrame({"sox": s / s.shift(1) - 1, "vol": r.rolling(N).std().shift(1), "ret": r})
def X(d): return np.c_[np.ones(len(d)), d["sox"].values * 50, d["vol"].values * 20]
def fit(d):
    d = d.dropna(subset=["sox", "vol", "ret"]); A = X(d); y = (d["ret"].values <= BIG).astype(float); w = np.zeros(3)
    if y.sum() < 30: return None
    for _ in range(40):
        p = 1 / (1 + np.exp(-A @ w)); g = A.T @ (y - p) - .5 * w; H = (A * (p * (1 - p))[:, None]).T @ A + .5 * np.eye(3); w = w + np.linalg.solve(H, g)
    return w
def prob(w, sox, vol): return float(1 / (1 + np.exp(-(w[0] + w[1] * sox * 50 + w[2] * vol * 20))))
