"""個別株の予測の幅（毎日更新）：起点＝最新の終値。SOXが同じ形だった過去局面の『今と同じ経過日数から先』の経路 × β。
初回予測（2026-11-25起点）は first に残し、実績との答え合わせに使う"""
import yfinance as yf,pandas as pd,numpy as np,json
from datetime import datetime,timezone,timedelta
def g(t,per="max"):
    d=yf.download(t,period=per,progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
old=json.load(open("data/stock_fan.json"))
SIG="2026-11-25";H=250
sp=g("^GSPC");sx=g("^SOX");vx=g("^VIX").reindex(sp.index).ffill();sxa=sx.reindex(sp.index).ffill()
A=((sxa/sxa.shift(5)-1<=-0.15)&(vx>=30)).fillna(False);ep=[];prev=None
for x in A[A].index:
    if prev is None or (x-prev).days>90: ep.append(x)
    prev=x
ep=[e for e in ep if e<pd.Timestamp("2026-01-01")]
P=np.array([np.log((sx[e:].iloc[:H+60]/sx[e:].iloc[0]).values) for e in ep if len(sx[e:])>=H+60])
sxd=np.log(sx).diff()
ix=json.load(open("data/idx_daily.json"))
out={"anchor":None,"signal":SIG,"episodes":[str(e.date()) for e in ep],"stocks":{},"updatedAt":datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="minutes")}
for t,n in {"285A.T":"キオクシア","4062.T":"イビデン","6857.T":"アドバンテスト"}.items():
    p=g(t,"2y")
    for d,v in (ix.get(n) or {}).items():  # Toolの確定終値で最新日を補う
        if pd.Timestamp(d) not in p.index: p.loc[pd.Timestamp(d)]=float(v)
    p=p.sort_index();anc=str(p.index[-1].date());out["anchor"]=anc
    k=len(p[SIG:])-1  # 合図から何営業日たったか
    r=np.log(p).diff();x=sxd.shift(1).reindex(r.index)
    df=pd.concat([r,x],axis=1).dropna().iloc[-120:];b=float(np.cov(df.iloc[:,0],df.iloc[:,1])[0,1]/np.var(df.iloc[:,1]))
    Q=P[:,k:k+H+1]-P[:,[k]]  # 今と同じ経過日数から先
    p0=float(p.iloc[-1]);paths=p0*np.exp(b*Q)
    q={kk:[round(float(v)) for v in np.percentile(paths,pc,axis=0)] for kk,pc in [("p10",10),("p25",25),("p50",50),("p75",75),("p90",90)]}
    T=[int(z.argmin()) for z in Q];M=[float(z.min()) for z in Q]
    tq=[int(v) for v in np.percentile(T,[25,50,75])];mq=[round(p0*np.exp(b*v)) for v in np.percentile(M,[25,50,75])]
    o=(old.get("stocks") or {}).get(n,{});first=o.get("first") or ({"anchor":old.get("anchor"),"p0":o.get("p0"),"p25":o["q"]["p25"],"p50":o["q"]["p50"],"p75":o["q"]["p75"],"trough_px":o.get("trough_px"),"trough_day":o.get("trough_day")} if o.get("q") else None)
    out["stocks"][n]={"t":t,"beta":round(b,2),"p0":round(p0),"k":k,"hi":round(float(p[-250:].max())),"q":q,"trough_day":tq,"trough_px":mq,"first":first}
    print(n,anc,"経過",k,"β",round(b,2),"今",round(p0),"底の日",tq,"底値",mq)
json.dump(out,open("data/stock_fan.json","w"),ensure_ascii=False)
