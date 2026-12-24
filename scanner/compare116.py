# 検証116：プライベートクレジット運用会社（BX・KKR・APO）の株が1年高値から−30%以下に沈んだ局面は、その後どうなったか
import yfinance as yf,pandas as pd,numpy as np
d=yf.download(["BX","KKR","APO","^GSPC","HYG","IEF"],period="max",progress=False,auto_adjust=True)["Close"];d.index=pd.to_datetime(d.index).tz_localize(None)
b=(d[["BX","KKR","APO"]].dropna().pct_change().mean(axis=1)+1).cumprod();dd=(b/b.rolling(252,min_periods=120).max()-1)*100
sp=d["^GSPC"];h20=(d.HYG/d.IEF).pct_change(20)*100;spdd=(sp/sp.rolling(252).max()-1)*100
print(f"今 運用会社3社平均 1年高値から {dd.iloc[-1]:.1f}%・S&P {spdd.iloc[-1]:.1f}%")
for th in (-25,-30):
    ep=[];last=-99
    for i in np.where((dd<=th).values)[0]:
        if i-last>60: ep.append(i)
        last=i
    print(f"\n■3社平均が−{-th}%以下（{len(ep)}回）")
    for i in ep:
        t=dd.index[i];f=sp.loc[t:].iloc[:91];mn=(f.min()/f.iloc[0]-1)*100 if len(f)>60 else np.nan
        f2=sp.loc[t:].iloc[:253];mn2=(f2.min()/f2.iloc[0]-1)*100 if len(f2)>200 else np.nan
        print(f" {t.date()} その時S&P {spdd.asof(t):+.1f}%・社債20日 {h20.asof(t):+.1f}% → S&P 90日内最安 {mn:+.1f}%・1年内最安 {mn2:+.1f}%")
