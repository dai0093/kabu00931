"""予測の成績（毎日）：最初に出した予測（指数11/20・個別株11/25）の幅に、実績が何日入ったかを数える。
80%の幅（p10〜p90）に入った日が5割未満なら『この予測方法は今回外れ』と判定する"""
import json
from datetime import datetime,timezone,timedelta
F=json.load(open("data/forecast_fan_first.json"));S=json.load(open("data/stock_fan.json"))
nk=json.load(open("data/nk_daily.json"));ix=json.load(open("data/idx_daily.json"))
out={"updatedAt":datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="minutes"),"items":[]}
def add(name,start,act,q,dates=None):
    days=[d for d in sorted(act) if d>start];n=len(days)
    if not n: return
    b={"上":0,"80%内":0,"50%内":0,"下":0};rows=[]
    for i,d in enumerate(days,1):
        j=dates.index(d) if dates and d in dates else i
        if j>=len(q["p50"]): break
        v=act[d];p10,p25,p75,p90=(q[k][j] if k in q else None for k in("p10","p25","p75","p90"))
        lo,hi=(p10,p90) if p10 else (p25,p75)
        if v>hi: b["上"]+=1
        elif v<lo: b["下"]+=1
        else: b["80%内" if p10 else "50%内"]+=1
        rows.append([d,round(v),q["p50"][j]])
    inside=b["80%内"]+b["50%内"];band="80%" if "p10" in q else "50%"
    need=0.8 if band=="80%" else 0.5
    out["items"].append({"name":name,"start":start,"n":len(rows),"band":band,"inside":inside,"above":b["上"],"below":b["下"],
      "last":rows[-1],"miss":inside<len(rows)*need*0.6,"bias":"上振れ" if b["上"]>b["下"] else "下振れ" if b["下"]>b["上"] else "なし"})
add("日経平均",F["idx"]["日経平均"]["date"],nk,F["idx"]["日経平均"]["q"],F["idx"]["日経平均"]["dates"])
for n,d in S["stocks"].items():
    f=d.get("first")
    if f: add(n,f["anchor"],ix.get(n,{}),{"p25":f["p25"],"p50":f["p50"],"p75":f["p75"]})
json.dump(out,open("data/forecast_score.json","w"),ensure_ascii=False,indent=1)
for x in out["items"]: print(x)
