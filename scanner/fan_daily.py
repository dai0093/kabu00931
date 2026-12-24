"""指数の1年予測（毎日更新）— 2026-12-15 作り直し（検証109・110）
旧：SOX急落＋VIX30の過去11局面をなぞる → 8/11が1997〜2002年に偏り、下向きに外れた（日経：80%幅に入った日 4/15）
新：『今と同じ下げの深さ（1年高値から±6ポイント）』かつ『同じ長期の流れ（3年線の上/下）』の日を1965年から全部集め、その後k日の騰落の分布を今日の値に当てはめる。
    区間を外した検証では10〜90%の幅に入ったのは約70%（目標80%）だったため、幅は5〜95%に広げる。
    向き（中央値）は5年区間で符号が変わる＝予測出来ない。幅だけを使う。
最初の予測（11/20、旧方法）は forecast_fan_first.json に固定し、答え合わせに使う"""
import sys as _s2,os as _o2;_s2.path.insert(0,_o2.path.dirname(_o2.path.abspath(__file__)));import yf_fix  # Yahooの日足の欠けを補う
import yfinance as yf,pandas as pd,numpy as np,json
from datetime import datetime,timezone,timedelta
H=250
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
F0=json.load(open("data/forecast_fan_first.json"))
nkd=json.load(open("data/nk_daily.json"));ixd=json.load(open("data/idx_daily.json"))
out={"method":"下げの深さ±6pt×3年線の同じ側の全日（検証110）","idx":{},"updatedAt":datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="minutes")}
for t,nm in [("^N225","日経平均"),("^GSPC","S&P500"),("^IXIC","NASDAQ")]:
    s=g(t);extra=nkd if nm=="日経平均" else ixd.get(nm,{})
    for d,v in extra.items():
        if pd.Timestamp(d) not in s.index: s.loc[pd.Timestamp(d)]=float(v)
    s=s.sort_index();dd=(s/s.rolling(252).max()-1)*100;up=s>s.rolling(750).mean()
    n0,u0=float(dd.iloc[-1]),bool(up.iloc[-1])
    idx=np.where((dd<=n0+6)&(dd>=n0-6)&(up==u0))[0];idx=idx[idx+H<len(s)-1]
    v=s.values;P=np.array([v[i:i+H+1]/v[i]-1 for i in idx])*100
    q=np.percentile(P,[5,25,50,75,95],axis=0);T=[int(np.argmin(p)) for p in P[::max(1,len(P)//400)]]
    last=float(s.iloc[-1]);d0=str(s.index[-1].date());days=pd.bdate_range(s.index[-1]+pd.Timedelta(days=1),periods=H)
    yrs=pd.Series(s.index[idx].year//5*5).value_counts().sort_index().to_dict()
    a0=F0["idx"][nm]["date"];k=len(s[a0:])-1
    out["idx"][nm]={"last":last,"date":d0,"k":k,"hi":float(s[-260:].max()),"dates":[d0]+[str(d.date()) for d in days],
      "q":{kk:[round(last*(1+x/100)) for x in q[i]] for i,kk in enumerate(["p10","p25","p50","p75","p90"])},  # p10/p90の欄に5%/95%点を入れる（幅を広げた）
      "trough_days":T,"n":len(P),"dd_now":round(n0,1),"above3y":u0,"years":{int(a):int(b) for a,b in yrs.items()},"lehman":None,
      "first":{"date":a0,"p25":F0["idx"][nm]["q"]["p25"][min(k,H)],"p50":F0["idx"][nm]["q"]["p50"][min(k,H)],"p75":F0["idx"][nm]["q"]["p75"][min(k,H)]}}
    print(nm,d0,"高値から",round(n0,1),"3年線上" if u0 else "3年線下","例",len(P),"60日後 5/50/95%",[round(last*(1+q[i][60]/100)) for i in (0,2,4)])
json.dump(out,open("data/forecast_fan.json","w"),ensure_ascii=False)
