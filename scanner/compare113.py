# 検証113：厳しめ（早め）の危機判定。閾値を下げた版で、危機を事前に捉えたか・誤報は何回か
import yfinance as yf,pandas as pd,numpy as np
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
hyg,ief,lqd,kre,sp,vix=g("HYG"),g("IEF"),g("LQD"),g("KRE"),g("^GSPC"),g("^VIX")
D=pd.DataFrame({"h":(hyg/ief).pct_change(20)*100,"i":(lqd/ief).pct_change(20)*100,"k":(kre/kre.rolling(252,min_periods=60).max()-1)*100,"k1":kre.pct_change()*100,"sp":sp,"v":vix}).dropna()
D["spdd"]=(D.sp/D.sp.rolling(252,min_periods=60).max()-1)*100
# 先の90日でS&Pが−15%以上下げたら「本当に崩れた」
fmin=np.array([(D.sp.iloc[i:i+91].min()/D.sp.iloc[i]-1)*100 if i+91<=len(D) else np.nan for i in range(len(D))])
R={"今の判定(5条件中2つ)":lambda r:((r.h<=-2).astype(int)+(r.i<=-2)+(r.k<=-25)+(r.k1<=-4)+(r.v>=45))>=2,
   "厳しめA(閾値を下げて2つ)":lambda r:((r.h<=-2).astype(int)+(r.i<=-1.5)+(r.k<=-20)+(r.k1<=-3)+(r.v>=30))>=2,
   "厳しめB(Aで3つ)":lambda r:((r.h<=-2).astype(int)+(r.i<=-1.5)+(r.k<=-20)+(r.k1<=-3)+(r.v>=30))>=3,
   "厳しめC(A＋S&P高値から−10%以下)":lambda r:(((r.h<=-2).astype(int)+(r.i<=-1.5)+(r.k<=-20)+(r.k1<=-3)+(r.v>=30))>=2)&(r.spdd<=-10)}
crises={"2008リーマン":("2008-05-01","2008-10-10"),"2020コロナ":("2020-01-15","2020-03-16"),"2022利上げ":("2022-01-01","2022-06-16"),"2011欧州":("2011-06-01","2011-08-08")}
for nm,f in R.items():
    m=f(D).values;ep=[];last=-99
    for i in np.where(m)[0]:
        if i-last>40: ep.append(i)
        last=i
    ok=[i for i in ep if not np.isnan(fmin[i])]
    hit=sum(fmin[i]<=-15 for i in ok)
    print(f"\n■{nm}：点灯 {len(ep)}回 → 90日内にS&P−15%以上 {hit}/{len(ok)}・90日内最安の中央値 {np.median([fmin[i] for i in ok]):+.1f}%")
    for c,(a,b) in crises.items():
        s=D.loc[a:b];w=np.where(f(s).values)[0]
        if len(w): t=s.index[w[0]];print(f"   {c}: 初点灯 {t.date()}（底まで残り{(D.sp.loc[t:b].min()/D.sp.loc[t]-1)*100:+.1f}%）")
        else: print(f"   {c}: 点灯せず")
    r=D.iloc[-1];print("   今日:", "点灯" if bool(f(D.iloc[[-1]]).iloc[0]) else "未点灯")
r=D.iloc[-1];print("\n今",D.index[-1].date(),{k:round(v,2) for k,v in r.items()})
