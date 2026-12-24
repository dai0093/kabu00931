"""検証134：画面の「SOX下落」（250日高値比）と、追加候補「米国の物価の加速」は、日経の下落を予測したか。
# ─ 採用基準（結果を見る前に固定。あとから変えない）─
#  結果：点灯後60営業日以内に日経−10%、かつ20営業日以内に−5%（検証46と同じ）
#  ① 前半（〜2011）・後半（2012〜）の両方で、両方の割合が全日の1.3倍以上（検証46と同じ）
#  ② 点灯が前半・後半とも30日以上、独立した局面（60営業日以上あけて数える）が各5回以上
#  ③ 円環シフト検定（点灯の並びを保って時期だけずらす）で、60日−10%の割合が前半・後半とも p<0.05
#  ①②③を全部満たした時だけ「予測出来た」。SOX下落は画面の点灯の線（−20%）で判定し、−10%（接近）は参考。
#  物価：前年比4%以上、かつ1年前の前年比より+1pt以上。公表の遅れを入れ、翌月20日から使う。"""
import io, json, urllib.request, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, yfinance as yf
def dl(t):
    x = yf.download(t, start="1965-01-01", auto_adjust=False, progress=False)["Close"].squeeze().dropna(); x.index = pd.to_datetime(x.index).tz_localize(None); return x
nk = dl("^N225")
for k, v in json.load(open("data/nk_daily.json")).items(): nk.loc[pd.Timestamp(k)] = float(v)
nk = nk.sort_index(); cal = nk.index; mid = pd.Timestamp("2012-01-01")
print("日経", cal[0].date(), "〜", cal[-1].date(), len(nk), "日")
def prev(s):  # 米国の終値は東京の翌営業日から使う
    ix = cal.searchsorted(s.index, side="right"); m = ix < len(cal); o = pd.Series(s.values[m], index=cal[ix[m]]); return o[~o.index.duplicated(keep="last")].reindex(cal).ffill()
a = nk.values
fut = lambda h: pd.Series([(a[i:i+h+1].min()/a[i]-1) if i+h < len(a) else np.nan for i in range(len(a))], index=cal)
e60 = (fut(60) <= -.10).astype(float).where(fut(60).notna()); e20 = (fut(20) <= -.05).astype(float).where(fut(20).notna())
sx = dl("^SOX"); sdd = prev((sx / sx.rolling(250).max() - 1).dropna()); print("SOX", sx.index[0].date(), "〜", sx.index[-1].date())
raw = urllib.request.urlopen("https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv", timeout=60).read().decode()
c = pd.read_csv(io.StringIO(raw), parse_dates=["Date"]).set_index("Date")["Consumer Price Index"].dropna(); yo = (c / c.shift(12) - 1) * 100
cp = pd.DataFrame({"y": yo, "d": yo - yo.shift(12)}).dropna(); cp.index = cp.index + pd.DateOffset(months=1) + pd.Timedelta(days=19)
u = cal.union(cp.index); cy = cp.y.reindex(u).ffill().reindex(cal); cd = cp.d.reindex(u).ffill().reindex(cal)
def runs(q, idx):  # 60営業日以上あけて数えた局面
    n, last = 0, -999; st = []
    for i in np.flatnonzero(q):
        if i - last > 60: n += 1; st.append(str(idx[i].date()))
        last = i
    return n, st
def test(nm, val, sig):
    ok = True; print("\n■", nm)
    base = val.notna()
    for k, m in (("前半", cal < mid), ("後半", cal >= mid)):
        w = m & base.values & e60.notna().values & e20.notna().values
        q = sig.values[w].astype(bool); x, z = e60.values[w], e20.values[w]
        if q.sum() == 0: print(f"  {k}: 点灯0日"); ok = False; continue
        h1, h2, b1, b2 = x[q].mean(), z[q].mean(), x.mean(), z.mean(); n, st = runs(q, cal[w])
        p = (1 + sum(x[np.roll(q, s)].mean() >= h1 - 1e-12 for s in range(20, len(q)-20, 5))) / (1 + len(range(20, len(q)-20, 5)))
        c1, c2, c3 = h1 >= 1.3*b1 and h2 >= 1.3*b2, q.sum() >= 30 and n >= 5, p < .05
        print(f"  {k}（{cal[w][0].date()}〜）: 点灯{q.sum()}日・{n}局面｜60日−10% {h1*100:.0f}%（全日{b1*100:.0f}%、{h1/b1:.2f}倍）｜20日−5% {h2*100:.0f}%（全日{b2*100:.0f}%、{h2/b2:.2f}倍）｜p={p:.3f}｜①{'○' if c1 else '×'}②{'○' if c2 else '×'}③{'○' if c3 else '×'}｜{st}")
        ok &= bool(c1 and c2 and c3)
    print("  判定：", "予測出来た" if ok else "予測出来なかった", "｜今", "点灯" if bool(sig.iloc[-1]) else "消灯", round(float(val.iloc[-1]), 3)); return ok
R = {"SOX下落": test("SOX下落 250日高値比≤−20%（画面の点灯の線）", sdd, sdd <= -.20)}
test("【参考】SOX下落 250日高値比≤−10%（接近の線）", sdd, sdd <= -.10)
R["物価の加速"] = test("米国の物価 前年比4%以上かつ1年前より+1pt", cy, (cy >= 4) & (cd >= 1))
print("\n結果", R)
