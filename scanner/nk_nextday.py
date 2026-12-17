"""翌日の日経の向きの予測（検証127）：日経の前日比% ＝ a ＋ b×前夜SOX% ＋ c×ドル円%（直近10年＝2,500営業日で毎朝作り直す）。
2000年以降の毎年の答え合わせ：向きの当たり62.5%（いつも上なら52%）、予測が±1%以上の日は82%。5年ごとすべてで60〜64%。
毎朝の予測を data/pred_ledger.json の daily に記録し、pred_judge.py が引け後に答え合わせする"""
import json,os,urllib.request,urllib.parse
import yfinance as yf,pandas as pd,numpy as np
from datetime import datetime,timezone,timedelta
JST=timezone(timedelta(hours=9));now=datetime.now(JST);today=now.date()
if today.weekday()>=5: raise SystemExit("休日")
try:
    import holidays
    if today in holidays.Japan(years=today.year) or (today.month==1 and today.day<=3) or (today.month==12 and today.day==31): raise SystemExit("休場")
except ImportError: pass
def g(t):
    d=yf.download(t,period="15y",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
nk=g("^N225")
for k,v in json.load(open("data/nk_daily.json")).items(): nk.loc[pd.Timestamp(k)]=float(v)
nk=nk.sort_index();nk=nk[~nk.index.duplicated(keep="last")];nk=nk[nk.index.date<today]
sox,jpy=g("^SOX"),g("JPY=X")
def prev(x,idx): r=x.pct_change()*100;return r.reindex(idx-pd.Timedelta(days=1),method="ffill").values
D=pd.DataFrame({"y":nk.pct_change().values*100,"sox":prev(sox,nk.index),"jpy":prev(jpy,nk.index)},index=nk.index).dropna().iloc[-2500:]
b=np.linalg.lstsq(np.c_[np.ones(len(D)),D.sox,D.jpy],D.y,rcond=None)[0]
# 前夜＝今日より前の最後の米国の終値
s=sox[sox.index.date<today];j=jpy[jpy.index.date<=today]
s1=float((s.iloc[-1]/s.iloc[-2]-1)*100);j1=float((j.iloc[-1]/j.iloc[-2]-1)*100);sd=str(s.index[-1].date())
p=float(b[0]+b[1]*s1+b[2]*j1);base=float(nk.iloc[-1]);bd=str(nk.index[-1].date())
hit="82%" if abs(p)>=1 else "62%"
out={"date":str(today),"at":now.isoformat(timespec="minutes"),"pred":round(p,2),"base":round(base,2),"base_date":bd,"target":round(base*(1+p/100)),
     "sox":round(s1,2),"sox_date":sd,"jpy":round(j1,2),"coef":[round(float(x),3) for x in b],"hit_rate":hit,
     "dir":"上" if p>0 else "下","note":f"日経% ＝ {b[0]:+.3f} ＋ {b[1]:.3f}×前夜SOX({s1:+.2f}%) ＋ {b[2]:.3f}×ドル円({j1:+.2f}%) ＝ {p:+.2f}%"}
json.dump(out,open("data/nk_nextday.json","w"),ensure_ascii=False,indent=1)
L=json.load(open("data/pred_ledger.json")) if os.path.exists("data/pred_ledger.json") else {}
L.setdefault("daily",[])
if not any(x["date"]==out["date"] for x in L["daily"]): L["daily"].append({k:out[k] for k in ("date","pred","base","base_date","target","sox","jpy","dir")})
json.dump(L,open("data/pred_ledger.json","w"),ensure_ascii=False,indent=1)
print(out)
