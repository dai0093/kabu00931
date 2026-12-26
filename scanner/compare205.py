"""検証205（前半〜2011・後半2012〜で判定）（週次点検 2026-12-26）：12/23のように『SOX前夜≤−4%だけ』で1本鳴った日は、持ち高の目安を下げる価値があるか。
問い：①SOX単独の日は、その後10営業日以内に日経−5%/−8%が起きやすいか（予測出来たか） ②方針C（維持20日＋社債20日≤−2%で0%）で、SOX単独の日を数えない／維持10日に縮めると、前半(〜2011)・後半(2012〜)・急落40件でどう変わるか。
採用条件：前半・後半とも最大下落が悪化せず、急落40件の最悪も悪化しないこと（暴落回避が絶対条件）。"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, yfinance as yf
G = {}; exec(open("scanner/compare28.py").read().split("hold = pd.Series(1.0, index=cal)")[0], G)
cal, sc0, run, st, epi, mid, RULES, nk = G["cal"], np.asarray(G["score"]), G["run"], G["st"], G["epi"], pd.Timestamp("2012-01-01"), G["RULES"], G["nk"]
x = yf.download(["HYG", "IEF"], start="2007-01-01", auto_adjust=True, progress=False)["Close"].dropna(); x.index = pd.to_datetime(x.index).tz_localize(None)
q = (x["HYG"] / x["IEF"]).pct_change(20)
idx = cal.searchsorted(q.index, side="right"); m = idx < len(cal); q = pd.Series(q.values[m], index=cal[idx[m]]); q = q[~q.index.duplicated(keep="last")].reindex(cal).ffill()
cap = (q <= -0.02).fillna(False).values
sox = RULES["SOX前夜≤-4%"].reindex(cal).fillna(False).values
solo = sox & (sc0 == 1)
c = nk.values; n = len(c)
fm = np.full(n, np.nan)
for i in range(n - 10): fm[i] = c[i + 1:i + 11].min() / c[i] - 1
half = np.asarray(cal < mid)
print("前半/後半の境:", pd.Timestamp(mid).date(), " 期間:", cal[0].date(), "〜", cal[-1].date())
print("\n① SOX前夜≤−4%だけで1本鳴った日の、その後10営業日")
for nm, mk in (("前半", half), ("後半", ~half)):
    ok = ~np.isnan(fm) & mk
    for lab, sel in (("SOX単独の日", solo & ok), ("信号0本の日", (sc0 == 0) & ok), ("全日", ok)):
        v = fm[sel]
        print(f" {nm} {lab}: {sel.sum()}日 −5%到達 {np.mean(v <= -0.05)*100:.1f}% −8%到達 {np.mean(v <= -0.08)*100:.1f}%")
def pol(sc, hold=20, hold_solo=None):
    e = np.ones(len(sc))
    for i in range(len(sc)):
        sh = sc[max(0, i - hold + 1):i + 1].max()
        if hold_solo is not None:   # SOX単独の日は短い維持
            w = sc[max(0, i - hold + 1):i + 1].copy(); s = solo[max(0, i - hold + 1):i + 1]
            old = np.arange(len(w)) < len(w) - hold_solo; w[s & old] = 0; sh = w.max()
        v = 1.0 if sh == 0 else .5 if sh == 1 else .25 if sh == 2 else 0
        if cap[i]: v = 0.0
        e[i] = v
    return pd.Series(e, index=cal)
R = {}
def show(nm, e):
    r = run(e); a1, d1 = st(r, None, mid); a2, d2 = st(r, mid, None); mm, md, w = epi(r); R[nm] = (a1, d1, a2, d2, w)
    print(f"{nm} | 前半 {a1:+.0f}%・最大下落{d1:.0f}% | 後半 {a2:+.0f}%・{d2:.0f}% | 急落40件 平均{mm:.1f}% 最悪{w:.1f}% | 持ち高{e.mean()*100:.0f}%")
print("\n② 方針の比較")
show("今の方針（維持20日＋社債0%）", pol(sc0))
sc1 = np.where(solo, 0, sc0); show("SOX単独の日を数えない", pol(sc1))
show("SOX単独の日は維持10日", pol(sc0, 20, 10))
show("SOX単独の日は維持5日", pol(sc0, 20, 5))
show("持ちっぱなし", pd.Series(1.0, index=cal))
b = R["今の方針（維持20日＋社債0%）"]
print("\n③ 判定（前半・後半とも最大下落が悪化せず、急落40件の最悪も悪化せず、かつ騰落が改善したものだけ採用）")
for k, v in R.items():
    if k.startswith(("今の", "持ち")): continue
    ok = v[1] >= b[1] - 0.5 and v[3] >= b[3] - 0.5 and v[4] >= b[4] - 0.1 and v[0] > b[0] and v[2] > b[2]
    print(f" {k}: {'採用可' if ok else '採用しない'}（前半 {v[0]-b[0]:+.0f}pt/下落{v[1]-b[1]:+.1f}pt 後半 {v[2]-b[2]:+.0f}pt/下落{v[3]-b[3]:+.1f}pt 急落最悪{v[4]-b[4]:+.1f}pt）")
