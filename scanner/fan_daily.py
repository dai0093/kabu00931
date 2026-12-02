"""指数の1年予測（毎日更新）：検証91の11局面のうち『最初の予測(11/20)から今日までと同じ日数がたった時点から先』の道筋を、今日の値に当てはめる。最初の予測は forecast_fan_first.json に固定"""
import yfinance as yf,pandas as pd,numpy as np,json
from datetime import datetime,timezone,timedelta
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
F0=json.load(open("data/forecast_fan_first.json"));ep=[pd.Timestamp(e) for e in F0["episodes"]];H=250
nkd=json.load(open("data/nk_daily.json"));ixd=json.load(open("data/idx_daily.json"))
out={"episodes":F0["episodes"],"idx":{},"updatedAt":datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="minutes")}
for t,nm in [("^N225","日経平均"),("^GSPC","S&P500"),("^IXIC","NASDAQ")]:
    s=g(t);extra=nkd if nm=="日経平均" else ixd.get(nm,{})
    for d,v in extra.items():
        if pd.Timestamp(d) not in s.index: s.loc[pd.Timestamp(d)]=float(v)
    s=s.sort_index();a0=F0["idx"][nm]["date"];k=len(s[a0:])-1
    P=[];T=[];LE=None
    for e in ep:
        w=s[e:].iloc[:k+H+1]
        if len(w)<k+H+1: continue
        r=(w.values[k:]/w.values[k]-1)*100;P.append(r);T.append(int(np.argmin(r)))
        if str(e.date())=="2008-10-07": LE=r
    P=np.array(P);q=np.percentile(P,[10,25,50,75,90],axis=0);last=float(s.iloc[-1]);d0=str(s.index[-1].date())
    days=pd.bdate_range(s.index[-1]+pd.Timedelta(days=1),periods=H)
    out["idx"][nm]={"last":last,"date":d0,"k":k,"hi":float(s[-260:].max()),"dates":[d0]+[str(d.date()) for d in days],
      "q":{kk:[round(last*(1+v/100)) for v in q[i]] for i,kk in enumerate(["p10","p25","p50","p75","p90"])},"trough_days":T,"n":len(P),
      "lehman":[round(last*(1+v/100)) for v in LE] if LE is not None else None,
      "first":{"date":a0,"p25":F0["idx"][nm]["q"]["p25"][min(k,H)],"p50":F0["idx"][nm]["q"]["p50"][min(k,H)],"p75":F0["idx"][nm]["q"]["p75"][min(k,H)]}}
    print(nm,d0,"経過",k,"今",round(last),"底までの日数中央値",int(np.median(T)),"1年の最安中央値",round(np.median(P.min(axis=1)),1))
json.dump(out,open("data/forecast_fan.json","w"),ensure_ascii=False)
