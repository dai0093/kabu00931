"""AIニュースと先物の監視（3分おき）。①AI関連の悪い見出し（30分以内） ②ナスダック100先物・日経先物の急落 を見つけたら即通知。
判定（持ち高）には使わない＝通知だけ（効き目は未検証）。"""
import sys as _s2,os as _o2;_s2.path.insert(0,_o2.path.dirname(_o2.path.abspath(__file__)));import yf_fix  # Yahooの日足の欠けを補う
import sys as _s,os as _o;_s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)));import ntfy_once
import os,re,time,json,html,urllib.parse,urllib.request
from datetime import datetime,timedelta,timezone
from email.utils import parsedate_to_datetime
import yfinance as yf
JST=timezone(timedelta(hours=9));T=os.environ.get("NTFY_TOPIC")
Q=["OpenAI revenue","OpenAI","オープンAI","Nvidia","エヌビディア","AI bubble","AIバブル","CoreWeave","Anthropic revenue","data center capex","hyperscaler capex cut","Microsoft OpenAI","Oracle OpenAI","AI spending","半導体 急落","Nvidia indictment","Nvidia China smuggling","Nvidia export","NAND price","memory price","MATCH Act","Kioxia","キオクシア","メモリー 価格"]
NEG=re.compile(r"(?i)\b(?:miss(?:es|ed)?|below|short of|shortfall|falls short|slow(?:s|ing|down)?|slump\w*|cuts?|delay\w*|scrap\w*|cancel\w*|probe\w*|investigat\w*|downgrade\w*|warns?|warning|plunge\w*|tumbl(?:e|es|ed|ing)|sell-?offs?|bubble|default\w*|layoffs?|indict\w*|charg(?:e|es|ed)|falls?|fell|drops?|dropped|declin\w*|smuggl\w*|peak\w*|oversupply|export curbs?)\b|下回|未達|減速|鈍化|急落|暴落|延期|中止|削減|調査|格下げ|警告|下方修正|破綻|売り")
AIW=re.compile(r"(?i)openai|オープンAI|nvidia|エヌビディア|\bAI\b|ＡＩ|人工知能|chatgpt|gpt-|coreweave|anthropic|data ?center|データセンター|hyperscaler|半導体|semiconductor|chip|oracle|softbank|ソフトバンク|micron|broadcom|tsmc|kioxia|キオクシア|advantest|アドバンテスト|nand|dram|hbm|memory|メモリー|sandisk|samsung|sk ?hynix")
MKT=re.compile(r"(?i)\b(?:stocks?|shares?|price target|target price|target|diverting|smuggl\w*|export controls?|revenue|earnings|guidance|capex|spending|investors?|market|SOX|chip ?stocks?|10-Q|SEC|filing|contract prices?|prices?|valuation|debt|credit|bond)\b|株|株価|相場|市場|目標株価|決算|業績|投資|設備投資|価格|指数|先物")
OFF=re.compile(r"(?i)shoot|shooting|court docs|lawsuit victim|murder|suicide|luxury|security\b.*beneficiary")
seen=set();last_px={}
def in_hours():  # 通常の通知：平日8:00〜15:30（寄り付きの1時間前〜大引け）
    n=datetime.now(JST);return n.weekday()<5 and (8*60)<=n.hour*60+n.minute<=(15*60+30)
try:
    _st=json.load(open("data/live_alert.json"))
    if _st.get("date")==str(datetime.now(JST).date()):
        for k in _st.get("keys",[]): seen.add(tuple(k) if isinstance(k,list) else k)
except Exception: pass
import subprocess
ALOG=[];NIGHT=[]
try:
    _st2=json.load(open('data/live_alert.json'))
    NIGHT.extend(tuple(x) for x in _st2.get('night',[]))  # 夜間分は日付をまたいで朝まで持ち越す
    _td=str(datetime.now(JST).date())
    ALOG.extend(a for a in _st2.get('alerts',[]) if a.get('d')==_td)  # 2026-12-09修正：日付の無い・前日の警報は読み込まない
except Exception: pass
def snapshot():
    import pandas as pd
    today=datetime.now(JST).date();rows=[]
    for t,n in CB.items():
        try:
            d=yf.download(t,period="5d",interval="5m",progress=False,auto_adjust=False)
            d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];d=d.dropna();d.index=d.index.tz_convert("Asia/Tokyo")
            g=d[d.index.date==today];p=d[d.index.date<today]
            if len(g) and len(p):
                hi=float(g.High.max());px=float(g.Close.iloc[-1]);pc=float(p.Close.iloc[-1])
                rows.append({"n":n,"px":round(px,1),"fh":round((px/hi-1)*100,1),"fp":round((px/pc-1)*100,1),"hi_t":g.High.idxmax().strftime("%H:%M")})
        except Exception as e: print(t,e)
    return rows
def save_state(force=False):
    _td=str(datetime.now(JST).date())
    ALOG[:]=[a for a in ALOG if a.get("d")==_td]  # 2026-12-09修正：日付をまたいだ夜間の実行で前日分が「今日」に混ざっていた
    for k in [k for k in seen if isinstance(k,tuple) and len(k)>1 and any(isinstance(x,str) and re.fullmatch(r"\d{4}-\d\d-\d\d",x) and x!=_td for x in k)]: seen.discard(k)
    st={"at":datetime.now(JST).isoformat(timespec="minutes"),"date":str(datetime.now(JST).date()),"alerts":ALOG[-30:],"stocks":snapshot() if in_hours() else [],"keys":[list(k) for k in seen if isinstance(k,tuple)],"night":[list(x) for x in NIGHT[-20:]]}
    st["avg_fh"]=round(sum(r["fh"] for r in st["stocks"])/len(st["stocks"]),1) if st["stocks"] else None
    st["avg_fp"]=round(sum(r["fp"] for r in st["stocks"])/len(st["stocks"]),1) if st["stocks"] else None
    json.dump(st,open("data/live_alert.json","w"),ensure_ascii=False,indent=1)
    try:
        subprocess.run("git add data/live_alert.json && git commit -qm 'live alert' && for i in 1 2 3; do git pull -q --rebase -X theirs && git push -q && break; sleep 5; done",shell=True,timeout=90)
    except Exception as e: print("保存失敗",e)

def push(title,body,prio="5"):
    print("通知",title,body[:120])
    if not in_hours() and prio!="5": return
    try: ALOG.append({"d":str(datetime.now(JST).date()),"t":datetime.now(JST).strftime("%H:%M"),"title":title,"body":body.split("判定（持ち高）")[0].strip()[:300],"prio":prio})
    except Exception: pass
    if not T: return
    q=urllib.parse.urlencode({"title":title,"priority":prio,"tags":"rotating_light","click":"https://dai0093.github.io/kabu00931/signals.html"})
    try: ntfy_once.urlopen(urllib.request.Request(f"https://ntfy.sh/{T}?{q}",data=body.encode(),method="POST"),timeout=20)
    except Exception as e: print("ntfy失敗",e)
def news():
    hits=[]
    for kw in Q:
        for hl,gl,ce in (("en-US","US","US:en"),("ja","JP","JP:ja")):
            if (hl=="ja")!=bool(re.search(r"[ぁ-んァ-ン一-龥]",kw)): continue
            u="https://news.google.com/rss/search?"+urllib.parse.urlencode({"q":kw+" when:1h","hl":hl,"gl":gl,"ceid":ce})
            try: x=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=20).read().decode("utf-8","ignore")
            except Exception: continue
            for t,l,d in re.findall(r"<item>.*?<title>(.*?)</title>.*?<link>(.*?)</link>.*?<pubDate>(.*?)</pubDate>",x,re.S):
                t=html.unescape(t)
                try: age=(datetime.now(timezone.utc)-parsedate_to_datetime(d)).total_seconds()/60
                except Exception: continue
                kk=("news",re.sub(r"\W","",t.lower())[:30])
                if age<=30 and NEG.search(t) and AIW.search(t) and MKT.search(t) and not OFF.search(t) and t not in seen and kk not in seen:
                    seen.add(kk)  # 2026-12-04修正：AIと無関係の見出し（米雇用など）を除く
                    seen.add(t);hits.append((t,l,int(age)))
    return hits
def futs():
    out=[]
    for tk,nm,th15,th60 in (("NQ=F","ナスダック100先物",-0.8,-1.3),("NIY=F","日経平均先物(CME)",-0.8,-1.3),("^N225","日経平均",-0.8,-1.3),("^SOX","SOX指数",-1.5,-2.5)):
        try:
            d=yf.download(tk,period="2d",interval="5m",progress=False,auto_adjust=True)["Close"].squeeze().dropna()
            if len(d)<14: continue
            r15=(d.iloc[-1]/d.iloc[-4]-1)*100;r60=(d.iloc[-1]/d.iloc[-13]-1)*100
            worst=min(r15*1.6,r60)  # 15分の下げは1時間に換算して比べる
            tiers=[t for t in (th60,-2.5,-4.0,-6.0) if worst<=t]
            if not tiers: continue
            tier=min(tiers)
            if not in_hours() and tier>-2.5: continue  # 時間外は大きな下げだけ
            k=("fut",tk,str(datetime.now(JST).date()),tier)
            if k in seen: continue  # 同じ銘柄・同じ段階は1日1回。さらに悪化した時だけ再通知
            seen.add(k);out.append(f"{nm} 15分{r15:+.2f}%・1時間{r60:+.2f}%（段階{tier}%）")
        except Exception as e: print(tk,e)
    return out

# 1日の中の急落（その日の高値から）：検証103で、早め＝年20〜30回・本番＝年5〜15回になる下げ幅
DAY={"^N225":("日経平均",2.0,3.0),"200A.T":("日経半導体ETF",5.0,7.0),"6857.T":("アドバンテスト",7.0,10.0),"285A.T":("キオクシア",10.0,13.0),
     "4062.T":("イビデン",8.0,11.0),"5803.T":("フジクラ",8.0,11.0),"8035.T":("東京エレクトロン",6.0,8.0),"9984.T":("ソフトバンクG",7.0,10.0)}
def dayfall():
    out=[];big=0;today=datetime.now(JST).date()
    for tk,(nm,w1,w2) in DAY.items():
        try:
            d=yf.download(tk,period="5d",interval="5m",progress=False,auto_adjust=False)
            d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];d=d.dropna()
            d.index=d.index.tz_convert("Asia/Tokyo") if d.index.tzinfo else d.index.tz_localize("UTC").tz_convert("Asia/Tokyo")
            t=d[d.index.date==today]
            if len(t)<3: continue
            prev=float(d[d.index.date<today].Close.iloc[-1]);hi=float(t.High.max());px=float(t.Close.iloc[-1])
            fh=(px/hi-1)*100;fp=(px/prev-1)*100;tm=t.High.idxmax().strftime("%H:%M")
            for lv,th in (("本番",w2),("早め",w1)):
                if fh<=-th:
                    if lv=="本番": big+=1
                    k=(tk,str(today),lv)
                    if k not in seen:
                        seen.add(k);out.append(f"{'■' if lv=='本番' else '□'}{nm} 高値{hi:,.0f}（{tm}）から{fh:+.1f}%・前日比{fp:+.1f}%（基準−{th}%）")
                    break
        except Exception as e: print(tk,e)
    return out,big

# 検証104：AI関連7銘柄が15分でそろって下げた（5銘柄以上が−1.0%以下・平均−1.2%以下）＝急落の予兆。急落日15/15で検知、その後2時間でさらに−2%以上下げた割合36%（ふだん13%）
CB={"6857.T":"アドバンテスト","285A.T":"キオクシア","4062.T":"イビデン","5803.T":"フジクラ","8035.T":"東京エレクトロン","9984.T":"ソフトバンクG","200A.T":"半導体ETF"}
def corr_alarm():
    import pandas as pd
    today=datetime.now(JST).date();R={}
    for t,n in CB.items():
        try:
            d=yf.download(t,period="2d",interval="5m",progress=False,auto_adjust=False)
            d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];c=d.Close.dropna()
            c.index=c.index.tz_convert("Asia/Tokyo");c=c[c.index.date==today]
            if len(c)>=4: R[n]=(float(c.iloc[-1])/float(c.iloc[-4])-1)*100
        except Exception as e: print(t,e)
    if len(R)<5: return None
    down=[n for n,v in R.items() if v<=-1.0];avg=sum(R.values())/len(R)
    if len(down)>=5 and avg<=-1.2:
        k=("corr",str(today),int(avg//1))
        if k in seen: return None
        seen.add(k)
        return f"15分で{len(down)}/{len(R)}銘柄がそろって−1%以上下げた（平均{avg:+.1f}%）\n"+"、".join(f"{n}{R[n]:+.1f}%" for n in R)+"\n検証104：急落した15日すべてで高値の15〜20分後に検知。この合図の後2時間でさらに−2%以上下げた割合36%（ふだん13%）。判定（持ち高）は防御方針Cのまま。"
    return None

# 検証105：A＝寄り崩れ（9:20までに7銘柄の前日比の平均が−2%以下。急落日10/15・空振り8/45）
#          B＝ゆっくり下げ（7銘柄の平均がその日の高値から−3%。急落日15/15・空振り16/45）
def basket_alarm():
    import pandas as pd
    now=datetime.now(JST);today=now.date();rel=[];G={}
    for t,n in CB.items():
        try:
            d=yf.download(t,period="5d",interval="5m",progress=False,auto_adjust=False)
            d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];c=d.Close.dropna();c.index=c.index.tz_convert("Asia/Tokyo")
            g=c[c.index.date==today];p=c[c.index.date<today]
            if len(g) and len(p): rel.append((float(g.iloc[-1])/float(p.iloc[-1])-1)*100);G[n]=g/float(g.iloc[0])
        except Exception as e: print(t,e)
    out=[]
    if len(rel)>=5:
        avg=sum(rel)/len(rel)
        if (now.hour==9 and now.minute<=20) and avg<=-2.0 and ("A",str(today)) not in seen:
            seen.add(("A",str(today)));out.append(f"【寄り崩れ】7銘柄の前日比の平均 {avg:+.1f}%（9:20までに−2%以下）。検証105：急落日の10/15で出た（空振り8/45）")
    if len(G)>=5:
        bk=pd.DataFrame(G).ffill().mean(axis=1);fh=(bk.iloc[-1]/bk.max()-1)*100
        if fh<=-3.0 and ("B",str(today)) not in seen:
            seen.add(("B",str(today)));out.append(f"【ゆっくり下げ】7銘柄の平均がその日の高値（{bk.idxmax().strftime('%H:%M')}）から{fh:.1f}%。検証105：急落日15/15で出た（空振り16/45）")
    return out

# 検証107：連騰の後の朝の急騰＝反落しやすい（直前5日+15%以上かつ高値が前日比+5%以上 → 引けでマイナス19%・ふだん2%、高値→安値−8%以上15%・ふだん8%）
def surge_caution():
    today=datetime.now(JST).date();ups=[];p5=[]
    for t,n in CB.items():
        try:
            d=yf.download(t,period="15d",interval="1d",progress=False,auto_adjust=False);d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];d=d.dropna()
            m=yf.download(t,period="1d",interval="5m",progress=False,auto_adjust=False);m.columns=[c[0] if isinstance(c,tuple) else c for c in m.columns];m=m.dropna()
            past=d[d.index.date<today].Close
            if len(past)<6 or not len(m): continue
            ups.append((float(m.High.max())/float(past.iloc[-1])-1)*100);p5.append((float(past.iloc[-1])/float(past.iloc[-6])-1)*100)
        except Exception as e: print(t,e)
    if len(ups)<5: return None
    u=sum(ups)/len(ups);q=sum(p5)/len(p5);k=("surge",str(today))
    if u>=5 and q>=15 and k not in seen:
        seen.add(k);return f"AI関連7銘柄：直前5日で平均{q:+.1f}%上げた後、今朝さらに高値が前日比平均{u:+.1f}%。\n検証107：この形の日は、引けで前日比マイナスになる割合19%（ふだん2%）、高値から安値まで−8%以上崩れる割合15%（ふだん8%）。2023年以降は4日中3日が引けでマイナス（12/4を含む）。\n高値での買い増しは避け、持っているなら『売りの指示』の逆指値を確認。"
    return None
end=time.time()+float(os.environ.get("RUN_SEC","20700"))
while time.time()<end:
    try:
        h=news()
        if h and not in_hours():
            NIGHT.extend((t,l,a,datetime.now(JST).strftime("%m/%d %H:%M")) for t,l,a in h);h=[]
        if NIGHT and in_hours():
            push("【夜間のAIニュース】寝ている間の悪い見出し","\n".join(f"・{ts} {t}" for t,l,a,ts in NIGHT[:8])+"\n寄り付き前に先物・半導体株を確認。")
            NIGHT.clear()
        # 2026-12-08修正：ニュースの通知は30分に1回・1日4回まで（見出しが少しずつ違うと3分おきに出ていた）
        _nk=[k for k in seen if isinstance(k,tuple) and k[0]=="newspush" and k[1]==str(datetime.now(JST).date())]
        _last=max([k[2] for k in _nk],default=0)
        if h and (len(_nk)>=4 or time.time()-_last<1800): h=[]
        if h: seen.add(("newspush",str(datetime.now(JST).date()),time.time()))
        if h: push("【AIニュース】悪い見出しを検知",("\n".join(f"・{t}（{a}分前）" for t,l,a in h[:5]))+"\n先物・半導体株の動きを確認。判定（持ち高）は変えません（未検証の通知）。")
        f=futs()
        if f: push("【先物の急落】",("\n".join(f))+"\nニュースの確認を。判定（持ち高）はToolの防御方針Cのまま。")
        if 9<=datetime.now(JST).hour<16:
            n_=datetime.now(JST)
            if (n_.hour==9) or (n_.hour==10 and n_.minute<=30):
                sc=surge_caution()
                if sc: push("【注意】連騰の後の急騰＝反落しやすい形",sc,"4")
            for m in basket_alarm(): push("【AI株 急落の予兆】",m+"\n判定（持ち高）は防御方針Cのまま。","5")
            ca=corr_alarm()
            if ca: push("【AI株 そろって下落＝急落の予兆】",ca,"5")
        if 8<=datetime.now(JST).hour<16:
            df,big=dayfall()
            if df: push(("【AI株 一斉急落】" if big>=3 else "【1日の中の急落】"),"\n".join(df)+"\n■＝本番（年5〜15回の下げ幅）□＝早め（年20〜30回）。検証103。判定（持ち高）は防御方針Cのまま。","5" if big else "4")
    except Exception as e: print("ループ失敗",e)
    try:
        if in_hours() or ALOG or NIGHT: save_state()
    except Exception as e: print("状態保存失敗",e)
    time.sleep(180)
