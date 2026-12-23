# 検証133（2026-12-19 週次点検）：社債(HYG÷IEF)20日が−2%以下から戻る途中（−2%〜0%）は安全か。
# 画面の規則：−2%以下の間は0%、−2%より上に戻ったら「地銀株(KRE)が安値時より戻っていなければ見せかけ（検証111）」で0%継続。
# 検証111は「0%以上に戻った日」で測ったが、画面は「−2%より上」で判定している＝測った条件と使っている条件がずれている。
# ここでは日ごとの状態で分け、その後の日経の下げ（20日以内に−5%、60日以内に−10%）の起きやすさを
# 前半(2007〜2011)と後半(2012〜)で別々に数える。前半で決めた向きが後半でも同じなら「予測出来た」。
import yfinance as yf, pandas as pd, numpy as np
def g(t):
    d = yf.download(t, period="max", progress=False, auto_adjust=True, threads=False)["Close"].squeeze().dropna()
    d.index = pd.to_datetime(d.index).tz_localize(None); return d
hyg, ief, kre, nk = g("HYG"), g("IEF"), g("KRE"), g("^N225")
x = (hyg / ief).dropna(); h = (x / x.shift(20) - 1) * 100
k = (kre / kre.rolling(252, min_periods=60).max() - 1) * 100
D = pd.DataFrame({"h": h, "k": k}).dropna()
# 日経：米国の日 t の判定は、t より後の最初の東京の営業日の終値から測る（米国の引け後に分かる情報なので）
nkv = nk.values; nki = nk.index
def fut(t):
    j = nki.searchsorted(t, side="right")
    if j + 60 >= len(nkv): return None
    c = nkv[j]; m20 = nkv[j + 1:j + 21].min() / c - 1; m60 = nkv[j + 1:j + 61].min() / c - 1
    return m20 <= -0.05, m60 <= -0.10
rows = []
H, K, I = D.h.values, D.k.values, D.index
for i in range(40, len(D)):
    f = fut(I[i])
    if f is None: continue
    w = H[i - 39:i + 1]; lows = np.where(w <= -2)[0]
    if H[i] <= -2: st = "①−2%以下（0%の間）"
    elif len(lows):
        lo = i - 39 + lows[-1]; fake = K[i] <= K[lo]
        st = ("②−2%〜0%" if H[i] < 0 else "③0%以上") + ("・地銀戻らず（見せかけ）" if fake else "・地銀も戻った")
    else: st = "④平常（40日以内に−2%以下なし）"
    rows.append((I[i], st, f[0], f[1]))
R = pd.DataFrame(rows, columns=["d", "st", "a20", "a60"]).set_index("d")
def ep(s):  # 連続した日のかたまり＝1回と数える
    idx = s.index; n = 0; prev = None
    for d in idx:
        if prev is None or (d - prev).days > 10: n += 1
        prev = d
    return n
res = {}
for lab, sub in (("前半 2007〜2011", R[R.index < "2012-01-01"]), ("後半 2012〜", R[R.index >= "2012-01-01"])):
    b20, b60 = sub.a20.mean(), sub.a60.mean()
    print(f"\n【{lab}】全日 {len(sub)}日：20日以内に日経−5% {b20*100:.1f}%・60日以内に−10% {b60*100:.1f}%")
    for st in sorted(sub.st.unique()):
        s = sub[sub.st == st]
        r20, r60 = s.a20.mean(), s.a60.mean(); res.setdefault(st, {})[lab] = (r20 / b20 if b20 else np.nan, r60 / b60 if b60 else np.nan, len(s), ep(s))
        print(f"  {st}：{len(s)}日（{ep(s)}回）→ −5%/20日 {r20*100:.1f}%（基準の{r20/b20:.2f}倍）・−10%/60日 {r60*100:.1f}%（{r60/b60 if b60 else float('nan'):.2f}倍）")
print("\n判定（前半・後半とも基準の1.3倍以上、かつ各半分で5回以上＝危ないと予測出来た／0.8倍以下＝安全と予測出来た）")
for st, v in sorted(res.items()):
    if len(v) < 2: print(f"  {st}：片方の時期に無し → 判断できない"); continue
    a, b = v["前半 2007〜2011"], v["後半 2012〜"]
    enough = a[3] >= 5 and b[3] >= 5
    if enough and a[0] >= 1.3 and b[0] >= 1.3: msg = "危ない（予測出来た）"
    elif enough and a[0] <= 0.8 and b[0] <= 0.8: msg = "安全（予測出来た）"
    else: msg = "前半と後半で向きがそろわない／件数不足（予測出来なかった）"
    print(f"  {st}：前半 {a[0]:.2f}倍（{a[3]}回）・後半 {b[0]:.2f}倍（{b[3]}回）→ {msg}")
now = R.index[-1] if len(R) else None
print("\n今日の状態（参考・最新日）：", D.index[-1].date(), f"社債20日 {D.h.iloc[-1]:+.2f}%・KRE高値から {D.k.iloc[-1]:+.1f}%")
