# 検証115：プライベートクレジットの傷みを上場物で測る。今の位置と、社債(HYG)より先に動いたか
import yfinance as yf,pandas as pd,numpy as np
T=["BIZD","OWL","ARES","APO","BX","KKR","BXSL","ARCC","OBDC","CRWV","ORCL","HYG","IEF","^GSPC"]
d=yf.download(T,period="max",progress=False,auto_adjust=True)["Close"];d.index=pd.to_datetime(d.index).tz_localize(None)
print("今の位置（高値から・20日・5日）")
for t in T[:-2]:
    s=d[t].dropna()
    if len(s)<30: continue
    print(f" {t}: 1年高値から {(s.iloc[-1]/s[-252:].max()-1)*100:+.1f}%  20日 {(s.iloc[-1]/s.iloc[-21]-1)*100:+.1f}%  5日 {(s.iloc[-1]/s.iloc[-6]-1)*100:+.1f}%")
# BDC(BIZD)÷HYG：プライベートクレジットが公開社債より傷んでいるか
r=(d.BIZD/d.HYG).dropna();r20=r.pct_change(20)*100;h20=(d.HYG/d.IEF).pct_change(20)*100
print(f"\nBDC÷ハイイールド債 20日 {r20.iloc[-1]:+.2f}%（過去の下位5%は {r20.quantile(0.05):+.2f}%）")
# 先行性：BIZD÷HYG 20日が下位5%に入った日の後、HYG÷IEFが−2%以下になるまでの日数と、S&Pの90日内最安
sp=d["^GSPC"];thr=r20.quantile(0.05);ep=[];last=-99;ix=r20.index
for i in np.where((r20<=thr).values)[0]:
    if i-last>40: ep.append(i)
    last=i
print(f"\nBDCだけが先に傷んだ合図（下位5%）：{len(ep)}回")
for i in ep:
    t=ix[i];hh=h20.loc[t:].iloc[:61];k=np.where(hh.values<=-2)[0]
    already=h20.asof(t)<=-2;f=sp.loc[t:].iloc[:91];mn=(f.min()/f.iloc[0]-1)*100 if len(f)>60 else np.nan
    print(f" {t.date()} 社債は{'すでに悪化' if already else ('%d日後に悪化'%k[0] if len(k) else '60日内に悪化せず')}  S&P90日内最安 {mn:+.1f}%")
