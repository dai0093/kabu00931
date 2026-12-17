"""予測の答え合わせ（毎日）と、ロジックの信頼性の自動判定。
出典ごと（取り込み資料／Toolの予測）に、判定が出た予測を日付順に並べ、直近3つが続けてハズレなら信頼性『低』。
低になった時はntfyで1回知らせる。直近10件の当たり率が6割以上なら『高』、それ以外は『中』"""
import json,os,urllib.request,urllib.parse
from datetime import datetime,timezone,timedelta
JST=timezone(timedelta(hours=9));now=datetime.now(JST)
nk=json.load(open("data/nk_daily.json"));ix=json.load(open("data/idx_daily.json"))
S={"日経平均":nk,**ix}
def ser(n): d=S[n];return [(k,d[k]) for k in sorted(d)]
def after(n,base,k):
    s=ser(n);i=[j for j,(d,_) in enumerate(s) if d<=base]
    if not i: return None,None,[]
    i=i[-1];return s[i][1],s[i][0],s[i+1:i+1+k]
f=lambda v:f"{v:,.0f}"
def judge_event(d,p):
    t=p["t"]
    if t=="fact": return {"res":"結果","note":p["res"]}
    b,bd,nx=after(p["ix"],d,p["days"])
    if b is None: return {"res":"待ち","note":"データなし"}
    done=len(nx)>=p["days"]
    if t=="lower_close":
        lo=min([v for _,v in nx],default=None);hit=lo is not None and lo<b
        if not done and not hit: return {"res":"待ち","note":f"今のところ最安 {f(lo) if lo else '—'}（基準 {f(b)}）"}
        return {"res":"当たり" if hit else "ハズレ","when":nx[-1][0] if nx else d,"note":f"基準 {f(b)}／5営業日内の最安 {f(lo)}"}
    if t=="down":
        if not done: return {"res":"待ち","note":f"{len(nx)}/{p['days']}営業日"}
        e=nx[-1][1];r=(e/b-1)*100;r1=(nx[0][1]/b-1)*100
        return {"res":"当たり" if e<b else "ハズレ","when":nx[-1][0],"note":f"{p['ix']} {f(b)}→5営業日後 {f(e)}（{r:+.1f}%）。翌日は {r1:+.1f}%"}
    if t=="bottom":
        lo=min([v for _,v in nx],default=None);broke=lo is not None and lo<b
        if broke: return {"res":"ハズレ","when":[d2 for d2,v in nx if v<b][0],"note":f"{f(b)}を下回った（{f(lo)}）"}
        if not done: return {"res":"待ち","note":f"今のところ割れていない（{len(nx)}/{p['days']}営業日、最安 {f(lo) if lo else '—'}）"}
        return {"res":"当たり","when":nx[-1][0],"note":f"5営業日、{f(b)}を割らなかった"}
def judge_ck(c):
    s=ser("日経平均");today=s[-1][0]
    if c["t"]=="close_in":
        v=[x for x in s if x[0]<=c["from"]]
        if c["from"]>today or not v: return {"res":"待ち","note":"これから"}
        v=v[-1][1];return {"res":"当たり" if c["lo"]<=v<=c["hi"] else "ハズレ","when":c["from"],"note":f"実績 {f(v)}"}
    w=[v for d,v in s if c["from"]<=d<=c["to"]]
    if not w: return {"res":"待ち","note":"これから"}
    m=min(w);end=today>=c["to"]
    if m<c["lo"]: return {"res":"ハズレ","when":today,"note":f"最安 {f(m)}（幅より下）"}
    if m>c["hi"] and m<=c["lo"]+1e9 and end: return {"res":"ハズレ","when":c["to"],"note":f"最安 {f(m)}（幅より上）"}
    if c["lo"]<=m<=c["hi"] and end: return {"res":"当たり","when":c["to"],"note":f"最安 {f(m)}"}
    if m<c["lo"] or (c["hi"]<c["lo"]): pass
    # 期間中：底は下にしか動かない。幅の下限より上で、上限より下にまだ来ていない
    if m>c["hi"]: return {"res":"待ち","note":f"今のところ最安 {f(m)}（幅より上＝このままならハズレ）"}
    return {"res":"待ち","note":f"今のところ最安 {f(m)}（幅の中）"}
def state(items):
    # 検証125：幅（ヒストグラム・σ）は向きを当てる予測ではない。90%幅は90%入るのが当然なので、信頼性の判定に数えない
    j=[x for x in items if x["res"] in("当たり","ハズレ") and not x.get("band")];j.sort(key=lambda x:x["when"])
    seq="".join("○" if x["res"]=="当たり" else "×" for x in j)
    run=0
    for x in reversed(j):
        if x["res"]=="ハズレ": run+=1
        else: break
    last=j[-10:];rate=sum(x["res"]=="当たり" for x in last)/len(last) if last else None
    st="低" if run>=3 else ("高" if rate is not None and len(last)>=3 and rate>=0.6 else "中") if j else "未判定"
    return {"state":st,"miss_run":run,"seq":seq,"hits":sum(x["res"]=="当たり" for x in j),"n":len(j)}
out={"updatedAt":now.isoformat(timespec="minutes"),"rule":"直近3つが続けてハズレ→信頼性『低』／直近10件の当たり6割以上→『高』／それ以外→『中』","src":{}}
# 資料
C=json.load(open("data/catalysts.json"));items=[];ev={}
for x in C["dates"]:
    if x.get("pred"):
        r=judge_event(x["d"],x["pred"]);r.update(d=x["d"],claim=x["pred"].get("claim") or x["w"],fact=x["pred"].get("fact"));ev[x["d"]]=r
        if r["res"]!="結果": items.append(r)
sc=[]
for k,s in enumerate(C["scen"]):
    row=[]
    for c in s.get("chk",[]):
        r=judge_ck(c);r.update(nm=c["nm"],lo=c["lo"],hi=c["hi"]);row.append(r)
        if k==0: items.append({**r,"claim":f"メインシナリオ {c['nm']} {f(c['lo'])}〜{f(c['hi'])}円","d":c["from"]})
    sc.append(row)
out["src"]["資料"]={**state(items),"items":items,"events":ev,"scen":sc}
# Toolの予測：①旧方式の最初の予測（forecast_score）②新方式（12/15〜）の日経20営業日後の5〜95%帯を5営業日ごとに記録して判定
T=[];FS=json.load(open("data/forecast_score.json"))
for x in FS.get("items",[]):
    T.append({"d":x["start"],"claim":f"{x['name']} {x['band']}の幅（旧方式）","res":"ハズレ" if x["miss"] else "当たり","when":x["last"][0],"note":f"{x['n']}日中 幅の中{x['inside']}日・上{x['above']}日・下{x['below']}日"})
L=json.load(open("data/pred_ledger.json")) if os.path.exists("data/pred_ledger.json") else {"tool":[]}
F=json.load(open("data/forecast_fan.json"))["idx"]["日経平均"];s=ser("日経平均");dates=[d for d,_ in s]
lastsnap=L["tool"][-1]["d"] if L["tool"] else None
if F["date"] in dates and (lastsnap is None or dates.index(F["date"])-dates.index(lastsnap)>=5) and F["date"]!=lastsnap:
    L["tool"].append({"d":F["date"],"base":F["last"],"lo":F["q"]["p10"][20],"hi":F["q"]["p90"][20]})
for p in L["tool"]:
    i=dates.index(p["d"]);fut=s[i+1:i+21]
    if len(fut)<20: r={"res":"待ち","note":f"{len(fut)}/20営業日（幅 {f(p['lo'])}〜{f(p['hi'])}）"}
    else:
        v=fut[-1][1];r={"res":"当たり" if p["lo"]<=v<=p["hi"] else "ハズレ","when":fut[-1][0],"note":f"20営業日後 {f(v)}（幅 {f(p['lo'])}〜{f(p['hi'])}）"}
    T.append({"d":p["d"],"claim":"日経 20営業日後が5〜95%の幅（新方式）","band":True,**r})
for p in L.get("fixed",[]):  # 日付を決めた予測（検証119など）：期日の終値が幅に入ったか
    ss=ser(p["ix"]);v=[x for x in ss if x[0]==p["due"]]
    if not v: r={"res":"待ち","note":f"期日 {p['due'][5:].replace('-','/')}（幅 {f(p['lo'])}〜{f(p['hi'])}、中央 {f(p['mid'])}）"}
    else:
        x=v[0][1];r={"res":"当たり" if p["lo"]<=x<=p["hi"] else "ハズレ","when":p["due"],"note":f"実績 {f(x)}（幅 {f(p['lo'])}〜{f(p['hi'])}、50%の幅{'に入った' if p['lo50']<=x<=p['hi50'] else 'の外'}）"}
    T.append({"d":p["d"],"claim":p["claim"],"band":True,**r})
for p in L.get("paths",[]):  # 1日ごとの幅（検証124）：期間の終わりに、幅に入った日数で判定
    ss=dict(ser(p["ix"]));ks=sorted(p["days"]);got=[k for k in ks if k in ss];ins=sum(1 for k in got if p["days"][k][0]<=ss[k]<=p["days"][k][1])
    need=len(ks)-2
    if len(got)<len(ks): r={"res":"待ち","note":f"{len(got)}/{len(ks)}日経過・90%幅に入った日 {ins}"}
    else: r={"res":"当たり" if ins>=need else "ハズレ","when":ks[-1],"note":f"90%幅に入った日 {ins}/{len(ks)}（{need}日以上で当たり）"}
    T.append({"d":p["d"],"claim":p["claim"],"band":True,**r})
json.dump(L,open("data/pred_ledger.json","w"),ensure_ascii=False,indent=1)
out["src"]["Tool"]={**state(T),"items":T}
# 翌日の日経の向き（検証127）：毎朝の予測を、その日の終値で答え合わせ
NXT=[]
for x in L.get("daily",[]):
    a=nk.get(x["date"])
    if a is None: NXT.append({"d":x["date"],"claim":f"日経 {x['dir']}（{x['pred']:+.2f}%）","res":"待ち","note":"引け後に判定"});continue
    r=(a/x["base"]-1)*100;ok=(r>0)==(x["pred"]>0)
    NXT.append({"d":x["date"],"claim":f"日経 {x['dir']}（{x['pred']:+.2f}%）","res":"当たり" if ok else "ハズレ","when":x["date"],"note":f"実績 {r:+.2f}%（{a:,.0f}円）"})
out["src"]["翌日"]={**state(NXT),"items":NXT[-30:]}
# 翌日の向き（nextday.py・検証129）：言い切った予測だけを数える。参考の日は数えない
if os.path.exists("data/nextday.json"):
    N=json.load(open("data/nextday.json"));NI=[]
    for x in N.get("items",[]):
        if not x.get("decl"): continue
        r={"res":x["res"],"when":x["d"],"note":f"予測 {x['dir']}（{x['p']:+.2f}%）／実績 {x['act']:+.2f}%"} if x.get("res") in("当たり","ハズレ") else {"res":"待ち","note":f"予測 {x['dir']}（{x['p']:+.2f}%）"}
        NI.append({"d":x["d"],"g":f"{x['nm']}・{x['kind']}","claim":f"{x['nm']} {x['kind']}の向き（{x['d'][5:].replace('-','/')}）",**r})
    # 検証129と同じく、予測ごと（銘柄×寄り／終値）に並べて数える。同じ日の別銘柄は同じ米国の動きで一緒に外れるので、混ぜて数えない
    G={};[G.setdefault(x["g"],[]).append(x) for x in NI]
    GS={k:state(v) for k,v in G.items()};worst=max(GS.values(),key=lambda v:v["miss_run"]) if GS else state([])
    allst=state(NI);allst.update(state="低" if any(v["state"]=="低" for v in GS.values()) else allst["state"],miss_run=worst["miss_run"],seq=worst["seq"])
    out["src"]["翌日の向き"]={**allst,"items":NI,"groups":GS}
# 低になった時だけ通知
prev=json.load(open("data/pred_judge.json"))["src"] if os.path.exists("data/pred_judge.json") else {}
TOP=os.environ.get("NTFY_TOPIC")
for k,v in out["src"].items():
    if k in("Tool","翌日の向き") and v["state"]=="低" and (prev.get(k) or {}).get("state")!="低" and TOP:
        nm={"資料":"取り込み資料のシナリオ・日程","Tool":"Toolの株価予測","翌日の向き":"翌日の向きの予測（毎朝7時）"}[k]
        q=urllib.parse.urlencode({"title":f"【信頼性 低】{nm}が3回続けてハズレ","priority":"3","click":"https://dai0093.github.io/kabu00931/signals.html"})
        try: urllib.request.urlopen(urllib.request.Request(f"https://ntfy.sh/{TOP}?{q}",data=f"判定の並び（古い順）：{v['seq']}\nこの予測は参考にしないでください。判定は画面の各項目に表示しています。".encode(),method="POST"),timeout=30)
        except Exception as e: print("通知失敗",e)
json.dump(out,open("data/pred_judge.json","w"),ensure_ascii=False,indent=1)
for k,v in out["src"].items(): print(k,v["state"],v["seq"],[(x["d"],x["res"],x.get("note")) for x in v["items"]])
