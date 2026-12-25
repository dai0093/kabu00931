import sys as _s2,os as _o2;_s2.path.insert(0,_o2.path.dirname(_o2.path.abspath(__file__)));import yf_fix  # Yahooの日足の欠けを補う
import pandas as pd
# AI関連の分野ごとの波及（毎日）。分野の中央値で、高値からの下落・20日・5日・1日を出し、状態と向きを判定。履歴を残す。
import yfinance as yf, pandas as pd, numpy as np, json, os
from datetime import datetime, timezone, timedelta
JST=timezone(timedelta(hours=9))
SEC=[
 ("半導体（AI計算）",{"NVDA":"エヌビディア","6857.T":"アドバンテスト","285A.T":"キオクシア","SNDK":"サンディスク","4062.T":"イビデン","MU":"マイクロン","TSM":"TSMC","AVGO":"ブロードコム"}),
 ("AIクラウド",{"CRWV":"CoreWeave","NBIS":"Nebius","ORCL":"オラクル"}),
 ("巨大IT",{"MSFT":"マイクロソフト","GOOGL":"アルファベット","AMZN":"アマゾン","META":"メタ"}),
 ("電力",{"VST":"ビストラ","CEG":"コンステレーション","NRG":"NRG","9501.T":"東京電力","9503.T":"関西電力"}),
 ("建設・電気工事",{"PWR":"クアンタ","EME":"エムコー","1942.T":"関電工","1944.T":"きんでん","1803.T":"清水建設"}),
 ("不動産・データセンター",{"EQIX":"エクイニクス","DLR":"デジタル・リアルティ","8801.T":"三井不動産","8802.T":"三菱地所","1343.T":"J-REIT"}),
 ("プライベートクレジット",{"BX":"ブラックストーン","APO":"アポロ","KKR":"KKR","ARES":"アレス","OWL":"ブルー・アウル","ARCC":"エイリス(BDC)"}),
 ("投資会社・証券",{"9984.T":"ソフトバンクG","8473.T":"SBI HD","GS":"ゴールドマン","MS":"モルガン・スタンレー"}),
 ("銀行",{"KRE":"米地方銀行","JPM":"JPモルガン","8306.T":"三菱UFJ","1615.T":"銀行ETF"}),
]
tick=[t for _,d in SEC for t in d]+["HYG","IEF","LQD"]
raw=yf.download(tick,period="14mo",progress=False,auto_adjust=True,group_by="ticker",threads=True)
def ser(t):
    try: s=raw[t]["Close"].dropna()
    except Exception: return None
    return s if len(s)>30 else None
def met(s):
    v=s.values;return {"last":float(v[-1]),"date":str(s.index[-1].date()),"d1":(v[-1]/v[-2]-1)*100,"d5":(v[-1]/v[-6]-1)*100,"p5":(v[-6]/v[-11]-1)*100,"d20":(v[-1]/v[-21]-1)*100,"dd":(v[-1]/s[-250:].max()-1)*100}
out={"updatedAt":datetime.now(JST).strftime("%Y-%m-%dT%H:%M+09:00"),"sectors":[]}
for nm,d in SEC:
    rows=[]
    for t,n in d.items():
        s=ser(t)
        if s is None: continue
        m=met(s);m.update({"t":t,"n":n});rows.append(m)
    if not rows: continue
    med=lambda k:float(np.median([r[k] for r in rows]))
    dd,d20,d5,p5,d1=med("dd"),med("d20"),med("d5"),med("p5"),med("d1")
    st="lit" if (dd<=-25 or d20<=-12) else "near" if (dd<=-12 or d20<=-6) else "ok"
    tr="改善" if d5>=3 else "悪化中" if d5<=-3 else "横ばい"
    out["sectors"].append({"name":nm,"state":st,"trend":tr,"dd":round(dd,1),"d20":round(d20,1),"d5":round(d5,1),"p5":round(p5,1),"d1":round(d1,1),
        "items":[{k:(round(r[k],1) if isinstance(r[k],float) and k!="last" else r[k]) for k in ("n","t","last","date","d1","d5","d20","dd")} for r in rows]})
# 信用（事前登録の条件用）
try:
    c={}
    for a,b,k in [("HYG","IEF","hy20"),("LQD","IEF","ig20")]:
        x=(ser(a)/ser(b)).dropna();c[k]=round((x.iloc[-1]/x.iloc[-21]-1)*100,2)
    v=yf.download("^VIX",period="1mo",progress=False,auto_adjust=True)["Close"].squeeze().dropna();c["vix"]=round(float(v.iloc[-1]),1);c["vix_prev"]=round(float(v.iloc[-2]),1)
    k=ser("KRE");c["kre_dd"]=round((k.iloc[-1]/k[-250:].max()-1)*100,1);c["kre_1d"]=round((k.iloc[-1]/k.iloc[-2]-1)*100,2)
    try:  # 検証114：背景（原油・米10年金利・地政学リスク指数）
        o=yf.download("CL=F",period="6mo",progress=False,auto_adjust=True)["Close"].squeeze().dropna();c["oil60"]=round((o.iloc[-1]/o.iloc[-61]-1)*100,1)
        y=yf.download("^TNX",period="3mo",progress=False,auto_adjust=True)["Close"].squeeze().dropna();y.index=pd.to_datetime(y.index).tz_localize(None)
        c["tnx"]=round(float(y.iloc[-1]),2);c["tnx30"]=round(float(y.iloc[-1]-y.asof(y.index[-1]-pd.Timedelta(days=30))),2)
    except Exception as e: print("背景失敗",e)
    try:
        x=pd.read_excel("https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls");x["month"]=pd.to_datetime(x["month"]);gp=x.set_index("month")["GPR"].dropna()
        c["gpr"]=round(float(gp.iloc[-3:].max()/gp.iloc[-63:-3].median()),2);c["gpr_m"]=str(gp.index[-1].date())[:7]
    except Exception as e: print("GPR失敗",e)
    try:  # 検証115・116：プライベートクレジットを上場物で測る
        q=yf.download(["BX","KKR","APO","BIZD","HYG","CRWV"],period="2y",progress=False,auto_adjust=True)["Close"]
        b=(q[["BX","KKR","APO"]].dropna().pct_change().mean(axis=1)+1).cumprod();c["pc_mgr_dd"]=round(float((b.iloc[-1]/b[-252:].max()-1)*100),1)
        r=(q.BIZD/q.HYG).dropna();c["bdc_hy20"]=round(float((r.iloc[-1]/r.iloc[-21]-1)*100),2)
        w=q.CRWV.dropna();c["crwv_dd"]=round(float((w.iloc[-1]/w[-252:].max()-1)*100),1)
    except Exception as e: print("PC失敗",e)
    out["credit"]=c
except Exception as e:
    print("credit失敗",e)
    try:  # 2026-12-26修正：取得失敗時に欄ごと消えて監査が止まっていた（12/25 10:33）。前回値を「古い」印付きで残す
        _pc=json.load(open("data/sectors.json")).get("credit")
        if _pc: _pc["stale"]=True;_pc.setdefault("staleSince",datetime.now(JST).isoformat(timespec="minutes"));out["credit"]=_pc
    except Exception: pass
# 履歴
hp="data/sectors_hist.json";H=json.load(open(hp)) if os.path.exists(hp) else {}
day=datetime.now(JST).strftime("%Y-%m-%d");H[day]={s["name"]:{"state":s["state"],"dd":s["dd"],"d20":s["d20"]} for s in out["sectors"]}
H=dict(sorted(H.items())[-120:]);json.dump(H,open(hp,"w"),ensure_ascii=False)
json.dump(out,open("data/sectors.json","w"),ensure_ascii=False)
print("\n".join(f"{s['name']}: {s['state']} {s['trend']} 高値から{s['dd']}% 20日{s['d20']}% 5日{s['d5']}%" for s in out["sectors"]))
