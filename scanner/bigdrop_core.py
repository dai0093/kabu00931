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
BANDS = (0, .02, .05, .10, .20, 1.01)   # 点数の帯。確率は「過去に同じ帯だった日のうち、実際に大幅安になった割合」で出す
WARM, STEP, CAL = 500, 20, 250          # 学習開始までの日数・学習し直す間隔・確率を出し始めるまでの採点日数
def band(p): return np.clip(np.searchsorted(BANDS, p, side="right") - 1, 0, len(BANDS) - 2)
def walk(A):
    """A：d,c,sox,vol,ret（最後の日は ret が空でもよい）。各日について、その日より前だけで score（点数）・b（帯）・p（確率）・k/n（帯の実績）を付ける"""
    A = A.dropna(subset=["sox", "vol"]).sort_values(["d", "c"]).reset_index(drop=True).copy(); ds = np.array(sorted(A.d.unique())); A["score"] = np.nan
    for i in range(WARM, len(ds), STEP):
        w = fit(A[A.d < ds[i]]); m = (A.d >= ds[i]) & (A.d <= ds[min(i + STEP - 1, len(ds) - 1)])
        if w is not None: A.loc[m, "score"] = 1 / (1 + np.exp(-X(A[m]) @ w))
    A = A.dropna(subset=["score"]).copy(); A["b"] = band(A.score.values); y = (A.ret <= BIG).astype(int); y[A.ret.isna()] = 0; ok = A.ret.notna().astype(int)
    A["n"] = 0; A["k"] = 0
    for b in range(len(BANDS) - 1):
        m = A.b == b; day = pd.DataFrame({"d": A.d[m], "y": y[m], "o": ok[m]}).groupby("d").sum().cumsum().shift(1).fillna(0)   # 前日までの実績
        A.loc[m, "k"] = A.d[m].map(day["y"]).astype(int); A.loc[m, "n"] = A.d[m].map(day["o"]).astype(int)
    first = sorted(A.d.unique()); A["p"] = np.where((A.n >= 20) & (A.d >= (first[CAL] if len(first) > CAL else pd.Timestamp.max)), A.k / A.n.clip(lower=1), np.nan)
    return A
