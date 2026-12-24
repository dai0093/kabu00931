# 検証103：1日の中の急落（その日の高値から安値）の頻度。通知の基準を決めるため（2年分）
import yfinance as yf,pandas as pd,numpy as np
L={"日経平均":"^N225","日経半導体ETF":"200A.T","アドバンテスト":"6857.T","キオクシア":"285A.T","イビデン":"4062.T","フジクラ":"5803.T","東京エレクトロン":"8035.T","ソフトバンクG":"9984.T"}
for n,t in L.items():
    d=yf.download(t,period="2y",progress=False,auto_adjust=False);d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns]
    d=d.dropna();dd=(d.Low/d.High-1)*100;pc=(d.Low/d.Close.shift(1)-1)*100;yrs=len(d)/245
    s=f"{n}（{len(d)}日）:"
    for th in (1.5,2,3,4,5,6,7,8,10):
        k=int((dd<=-th).sum());s+=f" 高値から−{th}%以下 年{k/yrs:.0f}回"
    s+=f" ／今日 高値→安値 {dd.iloc[-1]:.1f}%"
    print(s)
