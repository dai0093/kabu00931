# 検証111：社債の『戻り』は本物か、デッドキャットバウンスか。地銀株(KRE)が一緒に戻ったかで分ける（2007年〜）
import yfinance as yf,pandas as pd,numpy as np
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
hyg,ief,kre,sp=g("HYG"),g("IEF"),g("KRE"),g("^GSPC")
x=(hyg/ief).dropna();h20=(x/x.shift(20)-1)*100;kdd=(kre/kre.rolling(252,min_periods=60).max()-1)*100
D=pd.DataFrame({"h":h20,"k":kdd,"sp":sp}).dropna()
ev=[];low=None
for i in range(1,len(D)):
    t=D.index[i]
    if D.h.iloc[i]<=-2: low=(t,D.k.iloc[i]);continue
    if low and D.h.iloc[i]>=0 and (t-low[0]).days<=40:   # −2%以下から0%以上へ戻った日
        ev.append((low[0],t,D.k.iloc[i]-low[1]));low=None
rows=[]
for lo,t,kch in ev:
    j=D.index.get_loc(t);nx=D.iloc[j+1:j+31]
    back=bool((nx.h<=-2).any());f60=(D.sp.iloc[j+60]/D.sp.iloc[j]-1)*100 if j+60<len(D) else np.nan
    rows.append((t,kch,back,f60))
print(f"社債20日が−2%以下から0%以上に戻った回数 {len(rows)}")
for lab,f in (("地銀株も戻った（KREの高値からの下げが縮んだ）",lambda r:r[1]>0),("地銀株は戻らなかった（下げが広がった）",lambda r:r[1]<=0)):
    s=[r for r in rows if f(r)]
    if not s: print(lab,"0回");continue
    print(f"\n{lab}：{len(s)}回 → 30日以内に社債がまた−2%以下 {sum(r[2] for r in s)}/{len(s)}・S&P60日後 中央値{np.nanmedian([r[3] for r in s]):+.1f}%")
    print("  ",", ".join(f"{r[0].date()}({r[1]:+.1f}pt→{'再悪化' if r[2] else '持続'})" for r in s))
