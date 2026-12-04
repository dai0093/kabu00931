"""検証109：「戻してよい合図」（SOX5日≥+5%・当日の信号0本・直近20営業日に信号あり）は、日経が高値から深く下げている局面（250日高値から−15%以下）でも効くか。
きっかけ：2026-11-30・12-02・12-03に合図が出たが、日経は高値から−15〜−18%、12-04に−2.8%。
事前に決めた判定：前半(〜2011)・後半(2012〜)の両方で、深い下げの局面の合図の後20営業日に「一度でも−5%以下」になる率が、同じ局面の合図なしの防御日より高い（または20日後平均が低い）なら「深い下げでは合図は危うい」＝予測出来た。片方だけなら予測出来なかった。
数え方：日ごとと、合図の連続の初日だけ（重複を減らす）。"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
G = {}; exec(open("scanner/compare28.py").read().split("hold = pd.Series(1.0, index=cal)")[0], G)
cal, score, nk, sox, mid = G["cal"], G["score"], G["nk"], G["sox"], G["mid"]
sc = pd.Series(np.asarray(score), index=cal)
nkc = nk.reindex(cal).ffill(); soxc = sox.reindex(cal).ffill()
sox5 = soxc.pct_change(5)
f20 = nkc.shift(-20) / nkc - 1
c = nkc.values; n = len(c); pm = np.full(n, np.nan)
for i in range(n - 20): pm[i] = np.nanmin(c[i + 1:i + 21]) / c[i] - 1
pm = pd.Series(pm, index=cal)
f1 = nkc.shift(-1) / nkc - 1
dd = nkc / nkc.rolling(250, min_periods=60).max() - 1
defence = (sc.rolling(20, min_periods=1).max() > 0) & (sc == 0)
sig = defence & (sox5 >= 0.05)
ok = f20.notna() & pm.notna()
def line(m):
    m = m & ok
    if m.sum() == 0: return "0日"
    return f"{int(m.sum())}日 20日後 平均{f20[m].mean()*100:+.2f}% 中央{f20[m].median()*100:+.2f}% | 途中で−5%以下 {(pm[m]<=-0.05).mean()*100:.0f}% 途中で−10%以下 {(pm[m]<=-0.10).mean()*100:.0f}% | 翌日 平均{f1[m].mean()*100:+.2f}%"
res = {}
for half, hm in (("前半（〜2011）", cal < mid), ("後半（2012〜）", cal >= mid)):
    print(f"\n== {half}")
    for lab, zm in (("深い下げ（250日高値から−15%以下）", dd <= -0.15), ("浅い下げ（−15%より上）", dd > -0.15)):
        s = sig & hm & zm; s0 = defence & ~sig & hm & zm
        first = s & ~s.shift(1, fill_value=False)
        print(f"{lab}\n  合図あり {line(s)}\n  （連続の初日だけ）{line(first)}\n  合図なし（防御中）{line(s0)}")
        m1, m0 = s & ok, s0 & ok
        if lab.startswith("深い"): res[half] = (float((pm[m1] <= -0.05).mean()) if m1.sum() else np.nan, float((pm[m0] <= -0.05).mean()) if m0.sum() else np.nan, float(f20[m1].mean()) if m1.sum() else np.nan, float(f20[m0].mean()) if m0.sum() else np.nan, int(m1.sum()))
print("\n深い下げの局面の合図の一覧（連続の初日）")
s = sig & (dd <= -0.15); first = s & ~s.shift(1, fill_value=False)
for d in cal[first.values]:
    print(f"  {d.date()} 高値から{dd[d]*100:.0f}% SOX5日{sox5[d]*100:+.1f}% → 翌日{f1[d]*100:+.1f}% 20日後{f20[d]*100:+.1f}% 途中の最安{pm[d]*100:+.1f}%")
print("\n判定（事前に決めた基準）")
bad = []
for half, (p1, p0, a1, a0, k) in res.items():
    b = (p1 > p0) or (a1 < a0)
    bad.append(b); print(f"  {half}: 途中で−5%以下 合図あり{p1*100:.0f}% vs なし{p0*100:.0f}% / 20日後平均 {a1*100:+.2f}% vs {a0*100:+.2f}% （{k}日）→ {'合図が劣る' if b else '合図が劣らない'}")
print("結論:", "予測出来た（深い下げでは合図は危うい：前半・後半とも）" if all(bad) else "予測出来なかった（前半・後半で一致せず、深い下げで合図が危ういとは言えない）" if any(bad) else "予測出来なかった（深い下げでも合図は劣らない＝合図の弱点は確認できず）")
print("今日:", cal[-1].date(), f"高値から{dd.iloc[-1]*100:.1f}% SOX5日{sox5.iloc[-1]*100:+.1f}% 信号{int(sc.iloc[-1])}本")
