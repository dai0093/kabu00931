"""検証111：株の買い候補（高値更新・100億・VIX停止＝本番と同じ）が負ける原因の調査。5年・全期間（前半後半に分けない）。
個別株だけの損益（待機資金のETF分を除く）で見る。画面の「過去5年の検証 +943万円」は待機資金を日経ETFで持った値上がりを含むため。
候補の原因（2026-12-11、結果を見る前に固定）：
 A 防御方針Cの持つ割合が100%未満の日の買い　B 日経が25日線の下の日の買い　C 対象銘柄の25日線より上の割合（騰落の広がり）が50%未満の日の買い
採用の決まり：その条件の取引が、全体でPF<1、かつ5件以上ある年の過半でPF<1（毎年同じ傾向）。満たした条件だけ「新規買い停止」に使う。
ほか：直近の8回で1勝以下になる区間がどれだけあったか（今回の試運転は8回1勝）と、損切りの値を飛び越えた損失の割合。"""
import json, sys
import numpy as np, pandas as pd, yfinance as yf
sys.path.insert(0, "scanner")
from core import plan, add_indicators, CAPITAL, MAX_POSITIONS
from data import load
import strategy
from strategy import is_breakout
from risk import factors, risk_off
from policy_c import frac
SLIP, FILL = 0.001, 0.998
U = json.load(open("data/universe_all.json", encoding="utf-8"))
raw = load("5y", codes=list(U), size=50, wait=10)
fr = {}
for c, df in raw.items():
    df = df.copy(); df.index = pd.to_datetime(df.index).tz_localize(None); fr[c] = add_indicators(df)
F = factors("6y"); roff = {d: risk_off(F.loc[d]) for d in F.index}
at = lambda d: F.index[max(F.index.searchsorted(d, side="right") - 1, 0)]
X = yf.download(["^N225", "^SOX", "1615.T", "KBE", "HYG", "IEF"], period="6y", auto_adjust=True, progress=False)["Close"].ffill()
X.index = pd.to_datetime(X.index).tz_localize(None)
nk = X["^N225"].dropna(); fc, _ = frac(nk, X["^SOX"], X["1615.T"], X["KBE"], X["HYG"], X["IEF"])
nk25 = nk < nk.rolling(25).mean()
ab = pd.DataFrame({c: d.Close > d.sma25 for c, d in fr.items()}).mean(axis=1)
start = max(min(d.index[0] for d in fr.values()) + pd.Timedelta(days=130), F.index[0])
def sim(d, i, p, mh=60):
    n = len(d)
    if i + 1 >= n or d.Low.iloc[i + 1] > p["entry"] * FILL: return None
    buy = min(d.Open.iloc[i + 1], p["entry"]) * (1 + SLIP)
    for k in range(i + 1, min(i + 1 + mh, n)):
        r = d.iloc[k]
        if r.Low <= p["stop"]:
            gap = k > i + 1 and r.Open < p["stop"]; px = r.Open if gap else p["stop"]
            return buy, px * (1 - SLIP), k, "損切り", gap
        if r.Close < r.sma25 and k + 1 < n: return buy, d.Open.iloc[k + 1] * (1 - SLIP), k + 1, "25日線割れ", False
    if i + mh < n: return buy, d.Close.iloc[i + mh] * (1 - SLIP), i + mh, "期限", False
    return None
strategy.MIN_TURNOVER = 100e8; pool = []
for c, d in fr.items():
    for i in range(86, len(d)):
        t = d.index[i]
        if t < start or not is_breakout(d, i) or roff[at(t)]: continue
        p = plan(d.Close.iloc[i], d.atr.iloc[i])
        if not p: continue
        s = sim(d, i, p)
        if not s: continue
        b, sl, k, why, gap = s
        pool.append({"date": t, "code": c, "vr": float(d.Volume.iloc[i] / d.vol20.iloc[i]), "shares": p["shares"], "cost": p["entry"] * p["shares"],
                     "buy": b, "sell": sl, "exit_date": d.index[k], "why": why, "gap": gap, "pnl": (sl - b) * p["shares"],
                     "A": float(fc.asof(t)) < 1, "B": bool(nk25.asof(t)), "C": float(ab.asof(t)) < .5, "Z": float(fc.asof(t)) == 0})
pool.sort(key=lambda t: (t["date"], -t["vr"]))
def take(skip=None):
    tr, op = [], []
    for t in pool:
        if skip and any(t[k] for k in skip): continue
        op = [o for o in op if o["exit_date"] > t["date"]]
        if len(op) >= MAX_POSITIONS or sum(o["buy"] * o["shares"] for o in op) + t["cost"] > CAPITAL or any(o["code"] == t["code"] for o in op): continue
        op.append(t); tr.append(t)
    return tr
def st(ts):
    w = [t for t in ts if t["pnl"] > 0]; gp = sum(t["pnl"] for t in w); gl = -sum(t["pnl"] for t in ts if t["pnl"] <= 0)
    return f"{len(ts)}回 勝{len(w)} 損益{gp-gl:+,.0f}円 PF{(gp/gl if gl else float('nan')):.2f}"
def pf(ts):
    gp = sum(t["pnl"] for t in ts if t["pnl"] > 0); gl = -sum(t["pnl"] for t in ts if t["pnl"] <= 0); return gp / gl if gl else 9
T = take(); print("期間", start.date(), "〜", nk.index[-1].date(), "銘柄", len(fr))
print("全体（個別株だけ）", st(T))
for y in sorted({t["date"].year for t in T}): print(" ", y, st([t for t in T if t["date"].year == y]))
res = {}
for k, nm in (("A", "持つ割合<100%"), ("B", "日経<25日線"), ("C", "広がり<50%")):
    a = [t for t in T if t[k]]; b = [t for t in T if not t[k]]
    ys = [y for y in sorted({t["date"].year for t in a}) if len([t for t in a if t["date"].year == y]) >= 5]
    bad = [y for y in ys if pf([t for t in a if t["date"].year == y]) < 1]
    ok = pf(a) < 1 and len(ys) > 0 and len(bad) * 2 > len(ys); res[k] = ok
    print(f"\n{k} {nm}：該当 {st(a)} ／ 非該当 {st(b)}")
    for y in ys: print("   ", y, "該当", st([t for t in a if t["date"].year == y]), "／非該当", st([t for t in b if t["date"].year == y]))
    print("   → PF<1の年", bad, "/", ys, "採用" if ok else "不採用")
    print("   この条件で新規買いを止めた場合（枠の空きも反映）：", st(take(k)))
wl = [sum(t["pnl"] > 0 for t in T[i:i + 8]) for i in range(len(T) - 7)]
print(f"\n8回で1勝以下の区間：{sum(w <= 1 for w in wl)}/{len(wl)}（{np.mean([w<=1 for w in wl])*100:.1f}%）")
bad8 = [i for i, w in enumerate(wl) if w <= 1]
if bad8: print("  その区間の買いのうち 持つ割合<100%", f"{np.mean([T[j]['A'] for i in bad8 for j in range(i,i+8)])*100:.0f}% 日経<25日線 {np.mean([T[j]['B'] for i in bad8 for j in range(i,i+8)])*100:.0f}% 広がり<50% {np.mean([T[j]['C'] for i in bad8 for j in range(i,i+8)])*100:.0f}%")
L = [t for t in T if t["pnl"] <= 0]; G = [t for t in L if t["gap"]]
print(f"損失{len(L)}回のうち損切り値を飛び越えた{len(G)}回、その損失合計{sum(t['pnl'] for t in G):+,.0f}円（損失全体{sum(t['pnl'] for t in L):+,.0f}円）")
print("\n試運転期間（2026-10-09〜）の再現："); [print(" ", t["date"].date(), t["code"], t["why"], f"{t['pnl']:+,.0f}", "A" if t["A"] else "-", "B" if t["B"] else "-", "C" if t["C"] else "-") for t in T if t["date"] >= pd.Timestamp("2026-10-09")]
print("直近の広がり", round(float(ab.iloc[-1]) * 100), "% 日経<25日線", bool(nk25.iloc[-1]), "持つ割合", float(fc.iloc[-1]))
print("\n追加の確認（結果を見た後に足した組み合わせ・参考）")
for k, nm in (("Z", "持つ割合0%で停止"), ("BZ", "日経<25日線 または 持つ割合0%で停止")):
    tt = take(k); print(" ", nm, st(tt)); [print("   ", y, st([t for t in tt if t["date"].year == y])) for y in sorted({t["date"].year for t in tt})]
print("  停止なし（再掲）", st(T))
json.dump({k: bool(v) for k, v in res.items()}, open("data/compare111.json", "w"), ensure_ascii=False)
