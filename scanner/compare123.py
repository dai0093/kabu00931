# 検証123：個別株の急落通知を「前日比−7%」一律から「日経で説明できない下げが自分の揺れの3倍」に変えると、通知の数と中身はどう変わるか
import sys,os;sys.path.insert(0,"scanner")
import yfinance as yf,pandas as pd,numpy as np
from universe import STOCKS
S={**STOCKS,"285A":"キオクシア","4062":"イビデン","5803":"フジクラ","5801":"古河電工","6525":"KOKUSAI","6976":"太陽誘電","8473":"SBI"}
d=yf.download([c+".T" for c in S]+["^N225"],period="3y",progress=False,auto_adjust=True)["Close"];d.index=pd.to_datetime(d.index).tz_localize(None)
r=d.pct_change()*100;m=r["^N225"];old=[];new=[]
for c,nm in S.items():
    x=r[c+".T"]
    if x.notna().sum()<300: continue
    df=pd.concat([x,m],axis=1).dropna();df.columns=["x","m"]
    b=df.x.rolling(250).cov(df.m)/df.m.rolling(250).var();res=df.x-b.shift(1)*df.m;sd=res.rolling(250).std().shift(1);z=res/sd
    q=df[df.index>="2025-01-01"];zq=z[q.index]
    for t in q.index[q.x<=-7]: old.append((t,nm,q.x[t],zq[t]))
    for t in zq.index[zq<=-3]: new.append((t,nm,q.x[t],zq[t]))
O=pd.DataFrame(old,columns=["d","n","r","z"]);N=pd.DataFrame(new,columns=["d","n","r","z"])
yrs=(r.index[-1]-pd.Timestamp("2025-01-01")).days/365
print(f"2025年1月〜：一律−7% {len(O)}件（年{len(O)/yrs:.0f}件・{O.d.nunique()}日）／新しい規則 {len(N)}件（年{len(N)/yrs:.0f}件・{N.d.nunique()}日）")
print(" 一律−7%で多い銘柄：",O.n.value_counts().head(6).to_dict())
print(" 新しい規則で多い銘柄：",N.n.value_counts().head(6).to_dict())
a=O[O.d.isin(O.d.value_counts()[O.d.value_counts()>=5].index)];print(f" 一律−7%のうち、同じ日に5銘柄以上（市場全体の下げ）：{len(a)}件・{a.d.nunique()}日")
b=N[N.d.isin(N.d.value_counts()[N.d.value_counts()>=5].index)];print(f" 新しい規則のうち、同じ日に5銘柄以上：{len(b)}件")
print(" 新しい規則だけで拾った例（前日比−7%より浅い）：",", ".join(f"{t.date()} {n} {x:+.1f}%(z{zz:.1f})" for t,n,x,zz in N[N.r>-7].tail(8).values))
print(" 今日の参考 12/16：イビデン−6.5%・キオクシア−4.9%（日経−1.7%）")
