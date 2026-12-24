# 検証112：米国株続落。今の状態（社債20日≤−2%・地銀株−20〜−25%・VIX<30）は過去どうなったか
import yfinance as yf,pandas as pd,numpy as np
def g(t,p="max"):
    d=yf.download(t,period=p,progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
print("直近10日の終値と前日比")
for t in ["^GSPC","^IXIC","^SOX","KRE","HYG","^VIX"]:
    s=g(t,"1mo");print(t," ".join(f"{i.strftime('%m/%d')}:{v:.1f}({c:+.1f}%)" for i,v,c in zip(s.index[-8:],s[-8:],(s.pct_change()*100)[-8:])))
hyg,ief,lqd,kre,sp,vix=g("HYG"),g("IEF"),g("LQD"),g("KRE"),g("^GSPC"),g("^VIX")
D=pd.DataFrame({"h":(hyg/ief).pct_change(20)*100,"i":(lqd/ief).pct_change(20)*100,"k":(kre/kre.rolling(252,min_periods=60).max()-1)*100,"sp":sp,"v":vix}).dropna()
D["spdd"]=(D.sp/D.sp.rolling(252).max()-1)*100
now=D.iloc[-1];print("\n今",D.index[-1].date(),{k:round(v,2) for k,v in now.items()})
m=(D.h<=-2)&(D.k<=-18)&(D.k>-25)&(D.v<30)
idx=[i for i,x in enumerate(m) if x];ep=[];last=-99
for i in idx:
    if i-last>40: ep.append(i)
    last=i
print(f"\n同じ状態の局面（40日空けて数える）：{len(ep)}回")
for i in ep:
    t=D.index[i];f=D.iloc[i:i+61]
    lit=((f.h<=-2).astype(int)+(f.i<=-2)+(f.k<=-25)+(f.v>=45))
    two=(lit>=2).any();mn=(f.sp.min()/D.sp.iloc[i]-1)*100;f60=(D.sp.iloc[i+60]/D.sp.iloc[i]-1)*100 if i+60<len(D) else np.nan
    print(f" {t.date()} S&P高値から{D.spdd.iloc[i]:.1f}% → 60日内に条件2つ点灯:{'はい' if two else 'いいえ'}  60日内最安{mn:+.1f}%  60日後{f60:+.1f}%")
