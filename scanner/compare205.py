# 検証205：サンタラリー（12/23終値→1/5終値）の今の位置と、残りの日数で基準を上回って終わる確率
import sys;sys.path.insert(0,"scanner");import yf_fix
import yfinance as yf,pandas as pd,numpy as np,json
from datetime import datetime,timezone,timedelta
JST=timezone(timedelta(hours=9));print("計算した時刻",datetime.now(JST).strftime("%m/%d %H:%M"))
for t in ["^N225","ES=F","NQ=F","NIY=F","JPY=X"]:
    try:
        x=yf.download(t,period="2d",interval="5m",progress=False,auto_adjust=True)["Close"].squeeze().dropna();x.index=x.index.tz_convert("Asia/Tokyo")
        print(f" {t} 最新 {x.index[-1].strftime('%m/%d %H:%M')} {float(x.iloc[-1]):,.2f}")
    except Exception as e: print(t,e)
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
for nm,t,done in (("S&P500","^GSPC",3),("日経平均","^N225",4)):
    s=g(t);rows=[]
    for y in range(1965 if nm=="日経平均" else 1950,2026):
        a=s[(s.index.year==y)&(s.index.month==12)];b=s[s.index.year==y+1]
        if len(a)<10 or len(b)<3: continue
        base=s[s.index<a.index[-5]].iloc[-1];win=list(a.iloc[-5:])+list(b.iloc[:2])
        mid=win[done-1];end=win[-1];rows.append((y,(mid/base-1)*100,(end/mid-1)*100,(end/base-1)*100))
    R=pd.DataFrame(rows,columns=["y","mid","rest","all"])
    print(f"\n■{nm}：{done}日目の終わりからの残り（{len(R)}年）：残りが上 {(R.rest>0).mean()*100:.0f}%・中央 {R.rest.median():+.2f}%・25〜75% {R.rest.quantile(.25):+.2f}〜{R.rest.quantile(.75):+.2f}%")
    for g0 in (0.2,0.8):
        print(f"  {done}日目で+{g0}%前後（0〜+{g0*2:.1f}%）の年 {(m:=((R.mid>0)&(R.mid<=g0*2))).sum()}回 → 最後に基準より上 {(R[m]['all']>0).mean()*100:.0f}%")
    print(f"  残りが −0.20% より悪かった年（S&Pの今の貯金を失う）{(R.rest<-0.20).mean()*100:.0f}%／−0.81% より悪かった年 {(R.rest<-0.81).mean()*100:.0f}%")
