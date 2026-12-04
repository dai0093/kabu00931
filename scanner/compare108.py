# 検証108：2019年8月8日のロシア・ニョノクサ爆発（サロフの核研究所の職員5人死亡、放射線の一時上昇）の時の市場の反応
import yfinance as yf,pandas as pd
for t,n in [("^N225","日経平均"),("^GSPC","S&P500"),("GC=F","金"),("CL=F","原油WTI"),("CCJ","カメコ(ウラン)"),("RUB=X","ドル/ルーブル"),("^VIX","VIX")]:
    d=yf.download(t,start="2019-08-01",end="2019-08-25",progress=False,auto_adjust=True)["Close"].squeeze().dropna()
    b=d[:"2019-08-08"].iloc[-1];print(n," ".join(f"{i.strftime('%m/%d')}:{(v/b-1)*100:+.1f}%" for i,v in d["2019-08-09":"2019-08-16"].items()))
