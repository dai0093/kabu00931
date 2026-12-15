"""個別株の予測の幅（毎日更新）— 2026-12-15 作り直し（検証109・110）
旧：SOX急落局面11例の経路×β → 3銘柄とも上に外れた（50%幅に入った日 0〜2/13）
新：SOXが『今と同じ下げの深さ（±6pt）』だった全日の、その後k日の騰落×β（直近120日）。幅は5〜95%。底の日付・底値の一点予測は出さない（当たらなかったため）
初回予測（11/25）は first に残し、答え合わせに使う"""
import yfinance as yf,pandas as pd,numpy as np,json
from datetime import datetime,timezone,timedelta
def g(t,per="max"):
    d=yf.download(t,period=per,progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
old=json.load(open("data/stock_fan.json"));H=250;SIG="2026-11-25"
sx=g("^SOX");dd=(sx/sx.rolling(252).max()-1)*100;n0=float(dd.iloc[-1])
idx=np.where((dd<=n0+6)&(dd>=n0-6))[0];idx=idx[idx+H<len(sx)-1];v=sx.values
L=np.log(np.array([v[i:i+H+1]/v[i] for i in idx]));sxd=np.log(sx).diff()
ix=json.load(open("data/idx_daily.json"))
out={"method":"SOXの同じ下げの深さ±6ptの全日×β（検証110）","anchor":None,"signal":SIG,"episodes":[],"n":len(L),"stocks":{},"updatedAt":datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="minutes")}
for t,n in {"285A.T":"キオクシア","4062.T":"イビデン","6857.T":"アドバンテスト"}.items():
    p=g(t,"2y")
    for d,val in (ix.get(n) or {}).items():
        if pd.Timestamp(d) not in p.index: p.loc[pd.Timestamp(d)]=float(val)
    p=p.sort_index();out["anchor"]=str(p.index[-1].date());k=len(p[SIG:])-1
    r=np.log(p).diff();x=sxd.shift(1).reindex(r.index);df=pd.concat([r,x],axis=1).dropna().iloc[-120:]
    b=float(np.cov(df.iloc[:,0],df.iloc[:,1])[0,1]/np.var(df.iloc[:,1]))
    p0=float(p.iloc[-1]);paths=p0*np.exp(b*L)
    q={kk:[round(float(z)) for z in np.percentile(paths,pc,axis=0)] for kk,pc in [("p10",5),("p25",25),("p50",50),("p75",75),("p90",95)]}
    o=(old.get("stocks") or {}).get(n,{});first=o.get("first")
    out["stocks"][n]={"t":t,"beta":round(b,2),"p0":round(p0),"k":k,"hi":round(float(p[-250:].max())),"q":q,"trough_day":None,"trough_px":None,"first":first}
    print(n,out["anchor"],"β",round(b,2),"今",round(p0),"60日後 5/50/95%",q["p10"][60],q["p50"][60],q["p90"][60])
json.dump(out,open("data/stock_fan.json","w"),ensure_ascii=False)
