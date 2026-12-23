# 検証124：年末までの1日ごとの幅（日経：12/15終値→12/30、S&P：12/15終値→12/31）。各日数で前後1年を除いた答え合わせも出す
import yfinance as yf,pandas as pd,numpy as np,json
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
NKD=["12/16","12/17","12/18","12/21","12/22","12/23","12/24","12/25","12/28","12/29","12/30"]
SPD=["12/16","12/17","12/18","12/21","12/22","12/23","12/24","12/28","12/29","12/30","12/31"]
out={}
for nm,t,days in (("日経平均","^N225",NKD),("S&P500","^GSPC",SPD)):
    s=g(t);T=json.load(open("data/nk_daily.json")) if nm=="日経平均" else json.load(open("data/idx_daily.json"))["S&P500"]
    for d0,x in T.items(): s.loc[pd.Timestamp(d0)]=float(x)   # Yahooの日付抜けをToolの確定終値で補う
    s=s.sort_index();s=s[~s.index.duplicated(keep="last")];s=s[:"2026-12-15"];v=s.values;n=len(v)
    print(nm,"最後の5日",[(str(a.date()),round(b)) for a,b in s.iloc[-5:].items()])
    dd=((s/s.rolling(252).max()-1)*100).values;up=(s>s.rolling(750).mean()).values
    n0,u0=dd[-1],up[-1];idx=np.where((np.abs(dd-n0)<=6)&(up==u0))[0];H=len(days);idx=idx[idx+H<n]
    P=np.array([v[i+1:i+H+1]/v[i]-1 for i in idx])*100;q=np.percentile(P,[5,25,50,75,95],axis=0);base=v[-1]
    # 前後1年を除いた答え合わせ（各日数）
    cov=[]
    for h in range(1,H+1):
        fut=np.full(n,np.nan);fut[:-h]=v[h:]/v[:-h]*100-100;ok=[]
        for tt in range(800,n-h,10):
            m=(np.abs(dd-dd[tt])<=6)&(up==up[tt])&~np.isnan(fut);m[max(0,tt-260):tt+260]=False
            if m.sum()<50: continue
            lo,hi=np.percentile(fut[m],[5,95]);ok.append(lo<=fut[tt]<=hi)
        cov.append(round(np.mean(ok)*100))
    print(f"\n■{nm}：12/15終値 {base:,.0f}・高値から {n0:.1f}%・同じ状態の日 {len(idx)}日")
    rows=[]
    for k,dname in enumerate(days):
        a=[base*(1+x/100) for x in q[:,k]]
        rows.append({"d":dname,"p5":round(a[0]),"p25":round(a[1]),"p50":round(a[2]),"p75":round(a[3]),"p95":round(a[4]),"cov":cov[k]})
        print(f" {dname}：中央 {a[2]:,.0f}（{q[2,k]:+.1f}%）・50% {a[1]:,.0f}〜{a[3]:,.0f}・90% {a[0]:,.0f}〜{a[4]:,.0f}・答え合わせ{cov[k]}%")
    out[nm]={"base":round(base,2),"rows":rows}
json.dump(out,open("data/yearend_path.json","w"),ensure_ascii=False,indent=1)
