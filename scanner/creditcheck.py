"""検証111：社債の『戻り』が本物か。社債20日が直近40日に−2%以下だったのに今は−2%より上、
しかし地銀株(KRE)の高値からの下げがその時より広がっている → デッドキャットバウンス（30日以内に再悪化14/18、本物の戻りは23/53）"""
import sys as _s2,os as _o2;_s2.path.insert(0,_o2.path.dirname(_o2.path.abspath(__file__)));import yf_fix  # Yahooの日足の欠けを補う
import yfinance as yf,pandas as pd
def check():
    d=yf.download(["HYG","IEF","KRE"],period="2y",progress=False,auto_adjust=True)["Close"].dropna()
    x=d.HYG/d.IEF;h=(x/x.shift(20)-1)*100;k=(d.KRE/d.KRE.rolling(252,min_periods=60).max()-1)*100
    D=pd.DataFrame({"h":h,"k":k}).dropna().iloc[-40:];now=D.iloc[-1];lows=D[D.h<=-2]
    if now.h<=-2 or not len(lows): return {"fake":False,"h20":round(now.h,2),"kre":round(now.k,1)}
    lo=lows.iloc[-1]
    return {"fake":bool(now.k<=lo.k),"h20":round(now.h,2),"kre":round(now.k,1),"low_date":str(lows.index[-1].date()),"kre_at_low":round(lo.k,1)}
if __name__=="__main__": print(check())
