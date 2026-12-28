"""暴落の型との類似（毎日更新）：高値6/25から今日までの日経と、過去7例の形を重ね、伸縮あり（検証80）も毎日当て直す"""
import yfinance as yf,pandas as pd,numpy as np,json
from datetime import datetime,timezone,timedelta
n=yf.download("^N225",period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();n.index=pd.to_datetime(n.index).tz_localize(None)
try:  # 確定終値（Toolの記録）で最新日を補う
    nd=json.load(open("data/nk_daily.json"))
    for d,v in nd.items():
        t=pd.Timestamp(d)
        if t not in n.index or pd.isna(n.get(t)): n.loc[t]=float(v)
    n=n.sort_index()
except Exception: pass
cur=n["2026-06-25":];c=(cur/cur.iloc[0]-1).values*100;L=len(c);EXT=130
cases={"ITバブル2000":"2000-04-12","リーマン2007":"2007-07-09","2015チャイナ":"2015-06-24","2018":"2018-10-02","コロナ2020":"2020-01-17","2024年8月":"2024-07-11","1990バブル":"1989-12-29"}
K=np.round(np.arange(0.4,2.51,0.05),2);ov={"cur":[round(float(x),2) for x in c]};wp={}
for k,d in cases.items():
    s=n[d:];s=(s/s.iloc[0]-1).values*100
    ov[k]=[round(float(x),2) for x in s[:L+EXT]]
    best=(9e9,None)
    for kk in K:
        if int(np.ceil((L+EXT)*kk))+1>len(s): continue
        y=np.interp(np.arange(L)*kk,np.arange(len(s)),s);r=float(np.sqrt(np.mean((y-c)**2)))
        if r<best[0]: best=(r,float(kk))
    if best[1]:
        kk=best[1];wp[k]={"k":kk,"rm":round(best[0],2),"curve":[round(float(np.interp(i*kk,np.arange(len(s)),s)),2) for i in range(L+EXT)]}
ov["updatedAt"]=wp["updatedAt"]=datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="minutes");ov["L"]=wp["L"]=L
json.dump(ov,open("data/crash_overlay.json","w"),ensure_ascii=False);json.dump(wp,open("data/crash_warp.json","w"),ensure_ascii=False)
print("類似 更新",L,{k:(v["k"],v["rm"]) for k,v in wp.items() if isinstance(v,dict)})
