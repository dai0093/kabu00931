"""AI関連の決算予定（毎朝）。今日〜2日以内なら通知。OpenAI・Anthropicは非上場で発表日が無い＝報道は事前に分からない"""
import sys as _s,os as _o;_s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)));import ntfy_once
import os,json,urllib.parse,urllib.request,pandas as pd,yfinance as yf
from datetime import datetime,timedelta,timezone
JST=timezone(timedelta(hours=9))
TK={"NVDA":"エヌビディア","AVGO":"ブロードコム","ORCL":"オラクル","MU":"マイクロン","MSFT":"マイクロソフト","GOOGL":"アルファベット","AMZN":"アマゾン","META":"メタ","TSM":"TSMC","AMD":"AMD","CRWV":"CoreWeave","ASML":"ASML","ARM":"アーム","SMCI":"スーパーマイクロ","6857.T":"アドバンテスト","285A.T":"キオクシア","4062.T":"イビデン","5803.T":"フジクラ","8035.T":"東京エレクトロン","9984.T":"ソフトバンクG"}
rows=[]
for t,n in TK.items():
    try:
        e=yf.Ticker(t).get_earnings_dates(limit=8)
        for d in e.index:
            dj=pd.Timestamp(d).tz_convert("Asia/Tokyo") if pd.Timestamp(d).tzinfo else pd.Timestamp(d)
            if dj>=pd.Timestamp.now(tz="Asia/Tokyo")-pd.Timedelta(days=1): rows.append({"t":t,"name":n,"at":dj.isoformat()[:16]})
    except Exception as ex: print(t,ex)
rows=sorted(rows,key=lambda r:r["at"])[:40]
json.dump({"updatedAt":datetime.now(JST).isoformat(timespec="minutes"),"events":rows},open("data/ai_events.json","w"),ensure_ascii=False,indent=1)
now=datetime.now(JST);soon=[r for r in rows if now.isoformat()[:16]<=r["at"]<=(now+timedelta(days=2)).isoformat()[:16]]
print(len(rows),"件",soon)
T=os.environ.get("NTFY_TOPIC")
if T and soon:
    body="\n".join(f"・{r['at'][5:16].replace('T',' ')} {r['name']}（{r['t']}）" for r in soon)+"\n検証102：エヌビディア・マイクロン・マイクロソフトの決算の翌日、アドバンテストの値動きはふだんの約1.4倍（2.3%→3.2〜3.6%）。ただし下げやすいわけではない（−3%以下の割合は増えない）。判定は防御方針Cのまま。"
    q=urllib.parse.urlencode({"title":"【AI決算の予定】2日以内","priority":"4"})
    ntfy_once.urlopen(urllib.request.Request(f"https://ntfy.sh/{T}?{q}",data=body.encode(),method="POST"),timeout=20)
