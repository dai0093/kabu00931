"""検証206：検証111（社債が戻っても地銀株KREが戻っていなければ『見せかけの戻り』として0%を続ける）は、前半(〜2011)・後半(2012〜)の両方で効くか。
①事象ごと：見せかけ判定の後30日以内に社債がまた−2%以下になった割合を、本物の戻りと前半・後半で比べる
②方針C（維持20日＋社債20日≤−2%で0%）に検証111を足した時の、累積・最大下落・急落40件の損失を前半・後半で比べる"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, yfinance as yf
G = {}; exec(open("scanner/compare28.py").read().split("hold = pd.Series(1.0, index=cal)")[0], G)
cal, sc0, run, st, epi, mid = G["cal"], np.asarray(G["score"]), G["run"], G["st"], G["epi"], G["mid"]
print("前半/後半の境:", mid)
x = yf.download(["HYG", "IEF", "KRE"], start="2006-01-01", auto_adjust=True, progress=False)["Close"].dropna(); x.index = pd.to_datetime(x.index).tz_localize(None)
h = (x["HYG"] / x["IEF"] / (x["HYG"] / x["IEF"]).shift(20) - 1) * 100
k = (x["KRE"] / x["KRE"].rolling(252, min_periods=60).max() - 1) * 100
D = pd.DataFrame({"h": h, "k": k}).dropna()
# creditcheck.check() と同じ判定を毎日（米国の終値で）再現
fake = np.zeros(len(D), bool); H, K = D.h.values, D.k.values
for i in range(len(D)):
    w = slice(max(0, i - 39), i + 1)
    if H[i] <= -2: continue
    lw = np.where(H[w] <= -2)[0]
    if not len(lw): continue
    fake[i] = K[i] <= K[w][lw[-1]]
fake = pd.Series(fake, index=D.index); capq = D.h <= -2
def to_tokyo(s):
    idx = cal.searchsorted(s.index, side="right"); m = idx < len(cal)
    t = pd.Series(s.values[m], index=cal[idx[m]]); return t[~t.index.duplicated(keep="last")].reindex(cal).ffill().fillna(False).astype(bool).values
cap_c, cap_f = to_tokyo(capq), to_tokyo(fake)
# ①事象：見せかけ判定が始まった日（前日はFalse）ごとに、30日以内に社債が再び−2%以下か
on = fake & ~fake.shift(1, fill_value=False)
print("\n① 見せかけの戻りと判定された回（開始日）→ 30営業日以内に社債20日がまた−2%以下")
for lab, a, b in (("前半", None, "2011-12-31"), ("後半", "2012-01-01", None)):
    ev = on[a:b]; ev = ev[ev].index; r = []
    for t in ev:
        j = D.index.get_loc(t); nx = D.h.iloc[j + 1:j + 31]
        if len(nx) < 30: continue
        r.append(bool((nx <= -2).any()))
    # 比べる基準：社債が−2%より上、直近40日に−2%以下があった日で、見せかけでない日（本物の戻り）
    real = (~fake) & (~capq) & (D.h.rolling(40).min() <= -2); rr = []
    for t in real[a:b][real[a:b]].index[::5]:
        j = D.index.get_loc(t); nx = D.h.iloc[j + 1:j + 31]
        if len(nx) == 30: rr.append(bool((nx <= -2).any()))
    print(f"  {lab}: 見せかけ {sum(r)}/{len(r)} = {100*np.mean(r) if r else float('nan'):.0f}% ／ 本物の戻りの日 {100*np.mean(rr) if rr else float('nan'):.0f}%（{len(rr)}日）")
def pol(hold=20, caps=()):
    e = np.ones(len(sc0))
    for i in range(len(sc0)):
        sh = sc0[max(0, i - hold + 1):i + 1].max(); v = 1.0 if sh == 0 else .5 if sh == 1 else .25 if sh == 2 else 0
        if any(c[i] for c in caps): v = 0.0
        e[i] = v
    return pd.Series(e, index=cal)
def ep(r, half):
    eq = (1 + r).cumprod().values; L = [eq[tr] / eq[a] - 1 for a, tr in G["E"] if (cal[a] >= pd.Timestamp("2012-01-01")) == bool(half) and cal[a] >= pd.Timestamp("2007-06-01")]
    return np.mean(L) * 100 if L else float("nan")
def show(nm, e):
    r = run(e); a1, d1 = st(r, "2007-06-01", "2011-12-31"); a2, d2 = st(r, "2012-01-01", None); mm, md, w = epi(r)
    print(f"{nm} | 前半(2007/6〜2011) {a1:+.0f}%・最大下落{d1:.0f}% | 後半(2012〜) {a2:+.0f}%・{d2:.0f}% | 急落40件 平均{mm:.1f}% 最悪{w:.1f}%（前半 {ep(r,0):.1f}% / 後半 {ep(r,1):.1f}%） | 持ち高{e.mean()*100:.0f}%")
    return r
print("\n② 方針Cのバックテスト")
A = pol(20, (cap_c,)); B = pol(20, (cap_c, cap_f))
rA = show("現行の前提：C維持20日＋社債≤−2%で0%", A); rB = show("＋検証111（見せかけの戻りで0%続行）", B)
show("持ちっぱなし", pd.Series(1.0, index=cal))
print("\n検証111で持ち高が変わった日数:", int((A != B).sum()), "／ 差の出た年:", sorted(set(A.index[A != B].year)))
for yr in sorted(set(A.index[A != B].year)):
    s = slice(str(yr), str(yr)); print(f"  {yr}: 現行 {((1+rA[s]).prod()-1)*100:+.1f}% / ＋111 {((1+rB[s]).prod()-1)*100:+.1f}%  最大下落 {st(rA, str(yr), str(yr))[1]:.1f}% / {st(rB, str(yr), str(yr))[1]:.1f}%")
print("\n今日:", D.index[-1].date(), "社債20日", round(D.h.iloc[-1], 2), "KRE高値比", round(D.k.iloc[-1], 1), "見せかけ", bool(fake.iloc[-1]))
