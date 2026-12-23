# 検証119：年末（日経12/30・S&P12/31）の推定。①同じ下げの深さの日の分布（今の方式）②12月16日→年末の季節 ③日銀利上げの前後
import yfinance as yf,pandas as pd,numpy as np
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
nk,sp=g("^N225"),g("^GSPC")
def fan(s,H,excl_year=None):
    dd=(s/s.rolling(252).max()-1)*100;up=s>s.rolling(750).mean();v=s.values
    n0,u0=dd.iloc[-1],up.iloc[-1]
    idx=np.where((dd<=n0+6)&(dd>=n0-6)&(up==u0))[0];idx=idx[idx+H<len(s)-1]
    return np.array([(v[i+H]/v[i]-1)*100 for i in idx]),n0,u0
def oos(s,H,step=5):
    # 過去の各日で、その日の前後1年を除いた同じ状態の日から5〜95%の幅を作り、H日後が入ったか
    dd=((s/s.rolling(252).max()-1)*100).values;up=(s>s.rolling(750).mean()).values;v=s.values;fut=np.full(len(v),np.nan);fut[:-H]=v[H:]/v[:-H]*100-100
    ok=[];n=len(v)
    for t in range(800,n-H-1,step):
        m=(np.abs(dd-dd[t])<=6)&(up==up[t])&~np.isnan(fut);m[max(0,t-260):t+260]=False
        if m.sum()<50: continue
        lo,hi=np.percentile(fut[m],[5,95]);ok.append(lo<=fut[t]<=hi)
    return np.mean(ok),len(ok)
for nm,s,H,end in (("日経平均",nk,11,"12/30"),("S&P500",sp,12,"12/31")):
    P,n0,u0=fan(s,H);last=s.iloc[-1]
    q=np.percentile(P,[5,25,50,75,95])
    cov,nn=oos(s,H)
    print(f"\n■{nm}：{s.index[-1].date()} 終値 {last:,.0f}・高値から {n0:.1f}%・3年線の{'上' if u0 else '下'} → {end}（{H}営業日後）")
    print(f" ①同じ状態の日 {len(P)}日：5% {q[0]:+.1f}%・25% {q[1]:+.1f}%・中央 {q[2]:+.1f}%・75% {q[3]:+.1f}%・95% {q[4]:+.1f}%")
    print(f"   値に直すと 5〜95%：{last*(1+q[0]/100):,.0f}〜{last*(1+q[4]/100):,.0f}・中央 {last*(1+q[2]/100):,.0f}")
    print(f"   この幅の答え合わせ（前後1年を除いて作った幅に入った割合）：{cov*100:.0f}%（{nn}回、狙いは90%）")
    # ② 季節：各年 12/15以前の最終日 → 年末最終日
    rows=[]
    for y in range(1965 if nm=="日経平均" else 1950,2026):
        a=s[(s.index.year==y)&(s.index.month==12)]
        b=a[a.index.day<=15];c=a.iloc[-1] if len(a) else None
        if len(b)==0: continue
        hi=s[:b.index[-1]].iloc[-252:].max()
        rows.append((y,(c/b.iloc[-1]-1)*100,(b.iloc[-1]/hi-1)*100))
    R=pd.DataFrame(rows,columns=["y","r","dd"]);w=R[R.dd<=-10]
    print(f" ②12/15→年末：全{len(R)}年 上昇 {(R.r>0).mean()*100:.0f}%・中央 {R.r.median():+.1f}%／高値から−10%以下の年 {len(w)}回 上昇 {int((w.r>0).sum())}/{len(w)}・中央 {w.r.median():+.1f}%")
    for b0 in range(1960,2026,10):
        x=R[(R.y>=b0)&(R.y<b0+10)]
        if len(x): print(f"   {b0}年代：上昇 {int((x.r>0).sum())}/{len(x)}・中央 {x.r.median():+.1f}%")
    print(f"   今年と同じ側（−10%以下）の年：{', '.join(f'{int(a)}({b:+.1f}%)' for a,b in zip(w.y,w.r))}")
# ③ 日銀の利上げ（決定日）：前々日終値→決定日・→8営業日後
hikes=["2000-08-11","2006-07-14","2007-02-21","2024-03-19","2024-07-31","2025-01-24","2025-12-19","2026-06-16","2026-09-18"]
print("\n■日銀利上げの前後（日経）：決定の2営業日前の終値を基準")
r0=[];r8=[]
for h in hikes:
    t=pd.Timestamp(h);i=nk.index.searchsorted(t)
    if i>=len(nk) or nk.index[i]!=t: print(" 日付ずれ",h);continue
    b=nk.iloc[i-2];d0=(nk.iloc[i]/b-1)*100;d8=(nk.iloc[i+8]/b-1)*100 if i+8<len(nk) else np.nan
    r0.append(d0);r8.append(d8);print(f" {h}：決定日まで {d0:+.1f}%・8営業日後まで {d8:+.1f}%")
r8=np.array(r8);r8=r8[~np.isnan(r8)]
print(f" 8営業日後：上昇 {(r8>0).sum()}/{len(r8)}・中央 {np.median(r8):+.1f}%")
# ふだんの10営業日
x=(nk/nk.shift(10)-1)*100;print(f" ふだんの10営業日：上昇 {(x>0).mean()*100:.0f}%・中央 {x.median():+.1f}%")
