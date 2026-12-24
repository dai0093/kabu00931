"""翌日の向きの予測（毎朝、米国の引け後・東京の寄り前に固定）と答え合わせ。
検証129で採用基準（A：いつも上と単独指標を上回る／B：10月以降も上回る／C：言い切った日の当たり65%以上・3回連続ハズレ250回あたり3回以下）を
満たしたものだけを出す。いずれも「単独」＝学習期間で一番効いた前夜の米国指標1つの直線式（毎月ではなく毎朝、前日までで学習し直す）。
・場中（寄り→引け）の向きは全銘柄で不採用（予測出来ない）ので出さない。
・先物（NIY=F等）はYahooの日足が壊れている・寄り後の値を含む（検証128）ので使わない。
・言い切り＝予測の強さが直近250日の自分の予測の上位30%。それ以外の日は「参考」で、答え合わせ（信頼性の判定）に数えない。
・一度固定した予測は書き換えない。"""
import sys as _s2,os as _o2;_s2.path.insert(0,_o2.path.dirname(_o2.path.abspath(__file__)));import yf_fix  # Yahooの日足の欠けを補う
import yfinance as yf,pandas as pd,numpy as np,json,os,sys
from datetime import datetime,timezone,timedelta
JST=timezone(timedelta(hours=9));NOW=datetime.now(JST)
CUT=None
if os.environ.get("ND_NOW"):   # 試験用：その時刻に戻して実行（その日以降のデータは使わない）
    NOW=datetime.fromisoformat(os.environ["ND_NOW"]).replace(tzinfo=JST);CUT=pd.Timestamp(NOW.date())
ADOPT={"日経平均":("^N225",["寄り","終値"]),"イビデン":("4062.T",["寄り"]),"アドバンテスト":("6857.T",["寄り"]),
       "東エレク":("8035.T",["寄り","終値"]),"SBG":("9984.T",["寄り","終値"]),"フジクラ":("5803.T",["寄り"])}
PX=["^GSPC","^NDX","^DJI","^SOX","^RUT","SMH","NVDA","AVGO","ORCL","MU","AMD","TSM","ASML","MSFT","META","AMZN","GOOGL",
    "HYG","LQD","KRE","XLF","TLT","JPY=X","DX-Y.NYB","^KS11","^HSI","^TWII"]
LV=["^VIX","^TNX","^FVX","^IRX"]
def dl(t):
    for _ in range(3):
        try:
            d=yf.download(t,period="12y",progress=False,auto_adjust=True)
            if len(d):
                d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];d.index=pd.to_datetime(d.index).tz_localize(None)
                d=d.dropna(subset=["Close"])   # Yahooは最新の行の終値が空欄（NaN）のことがある（12/15のS&P500）
                return d[d.index<CUT] if CUT is not None else d
        except Exception as e: print("dl err",t,e)
    return pd.DataFrame()
def rsi(c,n):
    d=c.diff();u=d.clip(lower=0).ewm(alpha=1/n).mean();v=(-d.clip(upper=0)).ewm(alpha=1/n).mean();return 100-100/(1+u/v)
def px_feats(c,p):
    f={};r1=c.pct_change()
    for k in (1,2,3,5,10,20,60): f[f"{p}_r{k}"]=c.pct_change(k)
    f[f"{p}_z1"]=r1/r1.rolling(60).std()
    for k in (5,20,50,200): f[f"{p}_ma{k}"]=c/c.rolling(k).mean()-1
    f[f"{p}_rsi2"]=rsi(c,2);f[f"{p}_rsi14"]=rsi(c,14)
    f[f"{p}_dd60"]=c/c.rolling(60).max()-1;f[f"{p}_dd250"]=c/c.rolling(250).max()-1
    f[f"{p}_vr"]=r1.rolling(5).std()/r1.rolling(60).std()
    return pd.DataFrame(f)
def lv_feats(c,p):
    f={f"{p}_lv":c}
    for k in (1,5,20): f[f"{p}_d{k}"]=c.diff(k)
    f[f"{p}_zl"]=(c-c.rolling(250).mean())/c.rolling(250).std()
    return pd.DataFrame(f)
def asof(df,idx,maxgap=6):
    s=df.index.values;pos=np.searchsorted(s,idx.values,side="left")-1
    ok=pos>=0;v=df.values;pp=np.where(ok,pos,0);vals=v[pp].astype(float);vals[~ok]=np.nan
    gap=(idx.values-s[pp]).astype("timedelta64[D]").astype(int);vals[gap>maxgap]=np.nan
    return pd.DataFrame(vals,index=idx,columns=df.columns)
import jpholiday
def closed(d): return d.weekday()>=5 or jpholiday.is_holiday(d) or (d.month==12 and d.day==31) or (d.month==1 and d.day<=3)
def next_bday(d):
    d=d+timedelta(days=1)
    while closed(d): d+=timedelta(days=1)
    return d
def nk_official():
    """日経の公式CSV（データ日付・終値・始値・高値・安値）。Yahooの日経は日が抜ける（12/15が無い）ため、こちらを優先"""
    import urllib.request,io
    try:
        raw=urllib.request.urlopen(urllib.request.Request("https://indexes.nikkei.co.jp/nkave/historical/nikkei_stock_average_daily_jp.csv",headers={"User-Agent":"Mozilla/5.0"}),timeout=30).read()
        t=raw.decode("shift_jis",errors="ignore");rows=[]
        for ln in t.splitlines()[1:]:
            c=[x.strip().strip('"') for x in ln.split(",")]
            if len(c)<5 or "/" not in c[0]: continue
            try: rows.append((pd.Timestamp(c[0].replace("/","-")),float(c[2]),float(c[1])))
            except: pass
        o=pd.DataFrame(rows,columns=["d","Open","Close"]).set_index("d").sort_index()
        return o[o.index<CUT] if CUT is not None else o
    except Exception as e:
        print("日経の公式CSVが取れない",e);return pd.DataFrame()
path=os.environ.get("ND_PATH","data/nextday.json")
L=json.load(open(path)) if os.path.exists(path) else {"items":[]}
D={t:dl(t) for t in set([v[0] for v in ADOPT.values()]+["^N225"]+PX+LV)}
# 米国の最新の引けの日（ニューヨーク時間16:15を過ぎていればその日、前なら前の平日）
from zoneinfo import ZoneInfo
ny=NOW.astimezone(ZoneInfo("America/New_York"));ses=ny.date() if (ny.hour,ny.minute)>=(16,15) else ny.date()-timedelta(days=1)
while ses.weekday()>=5: ses-=timedelta(days=1)
US=[t for t in PX+LV if t not in("^KS11","^HSI","^TWII","JPY=X")]
def fill_last(t):
    """日足に欠けている米国の取引日を、30分足のその日の値で補う（直近5日のどの日でも）。
    2026-12-24修正：Yahooの日足に12/22の行が無く、「12/23の前日比」に12/21→12/23の2日分（SOX −2.91%、正しくは+1.72%）を使い、
    半導体株の向きを逆に予測した。以前は最新の1日しか補っていなかった。"""
    d=D[t]
    try:
        h=yf.download(t,period="7d",interval="30m",progress=False,auto_adjust=True)
        h.columns=[c[0] if isinstance(c,tuple) else c for c in h.columns];h=h.dropna(subset=["Close"])
        h.index=h.index.tz_convert("America/New_York")
    except Exception as e:
        print("30分足も取れない",t,e);return len(d)>0 and d.index[-1].date()>=ses
    have={x.date() for x in d.index};add=[]
    for day in sorted({x.date() for x in h.index}):
        if day>ses or day in have: continue
        w=h[(h.index.date==day)&((h.index.hour<16)|((h.index.hour==16)&(h.index.minute==0)))]
        if len(w) and w.index[-1].hour>=15:
            add.append(pd.DataFrame({"Open":[w["Open"].iloc[0]],"Close":[w["Close"].iloc[-1]]},index=[pd.Timestamp(day)]))
            print("30分足で補った",t,day,round(float(w["Close"].iloc[-1]),2))
    if add: D[t]=pd.concat([d]+add).sort_index()
    return len(D[t])>0 and D[t].index[-1].date()>=ses
miss=[t for t in US if not fill_last(t)]
if miss: print("米国の最新の引けが無い：",miss)
EXT={}
for t in PX:
    if len(D[t]): EXT[t]=px_feats(D[t]["Close"],t.replace("^","").replace("=","").replace("-",""))
for t in LV:
    if len(D[t]): EXT[t]=lv_feats(D[t]["Close"],t.replace("^",""))
OF=nk_official()
if len(OF):
    y=D["^N225"][["Open","Close"]].copy();y=y[~y.index.isin(OF.index)];NKm=pd.concat([y,OF]).sort_index()
    print("日経：公式CSV",len(OF),"日（",OF.index[0].date(),"〜",OF.index[-1].date(),"）でYahooを置き換え")
    D["^N225"]=NKm
NK=D["^N225"]
us_last=D["^GSPC"].index[-1].date()
KEY=["^GSPC","^NDX","^DJI","^SOX","^RUT","SMH"]
us_ok=all(len(D[t]) and D[t].index[-1].date()>=ses for t in KEY)
# ── 答え合わせ（固定済みで結果が出ていないもの） ──
for it in L["items"]:
    if it.get("res"): continue
    d=D[ADOPT[it["nm"]][0]];day=pd.Timestamp(it["d"])
    if day not in d.index:
        if day.date()<(NOW.date()-timedelta(days=5)) and d.index[-1]>day: it["res"]="データなし";it["note"]="この日の値が取れない（数えない）"
        continue
    i=d.index.get_loc(day);pc=d["Close"].iloc[i-1]
    a=(d["Open"].iloc[i]/pc-1) if it["kind"]=="寄り" else (d["Close"].iloc[i]/pc-1)
    if it["kind"]=="終値" and day.date()==NOW.date() and NOW.hour<16: continue  # 引け前は判定しない
    it["act"]=round(a*100,2)
    it["res"]="引き分け" if a==0 else ("当たり" if (a>0)==(it["dir"]=="上") else "ハズレ")
# ── 予測（米国の引け後〜東京の寄り前だけ。固定済みなら書き換えない） ──
tk_last=NK.index[-1].date();target=next_bday(us_last)   # 米国の引け（東京の翌朝6時ごろ）→次の東京の営業日
made=[]
window=5<=NOW.hour<9   # 米国の引け（6時ごろ）の後〜東京の寄りの前だけ。米国の取引中は途中の値になるので作らない
if window and target==NOW.date() and not us_ok:
    print("主要な米国指数の最新の引けがそろわないので、今回は予測を作らない（次の実行でやり直す）",[(t,str(D[t].index[-1].date())) for t in KEY])
if window and target==NOW.date() and us_ok:
    # 米国の最新の引けが、東京の前営業日と同じ日以降（金曜の引け→月曜）。米国が休みでずれる日は作らない
    for nm,(tkr,kinds) in ADOPT.items():
        d=D[tkr].copy();d=d[(d["Close"]>0)&(d.index<pd.Timestamp(target))]
        prev=d.index[-1].date()
        if (target-prev).days>5: print("東京のデータが古い",nm,prev);continue
        idx=d.index.append(pd.DatetimeIndex([pd.Timestamp(target)]))
        X=pd.concat([asof(EXT[t],idx) for t in EXT],axis=1)
        dd=d.reindex(idx);own=px_feats(dd["Close"],"own").shift(1)
        own["own_gapprev"]=(dd["Open"]/dd["Close"].shift(1)-1).shift(1);own["own_oc_prev"]=(dd["Close"]/dd["Open"]-1).shift(1)
        if tkr!="^N225": own=pd.concat([own,asof(px_feats(NK["Close"],"nk"),idx)],axis=1)
        X=pd.concat([X,own],axis=1)
        for a,b,n in (("SOX_r1","GSPC_r1","sox_spx1"),("SOX_r5","GSPC_r5","sox_spx5"),("NVDA_r1","SOX_r1","nvda_sox1"),("HYG_r5","LQD_r5","credit5"),
                      ("HYG_r20","LQD_r20","credit20"),("KRE_r20","GSPC_r20","kre_spx20"),("ORCL_r1","NVDA_r1","orcl_nvda1")):
            if a in X and b in X: X[n]=X[a]-X[b]
        X["dow"]=idx.day_of_week;X["dec"]=(idx.month==12).astype(float)
        Y={"寄り":dd["Open"]/dd["Close"].shift(1)-1,"終値":dd["Close"].pct_change()}
        for kind in kinds:
            if any(x["d"]==str(target) and x["nm"]==nm and x["kind"]==kind for x in L["items"]): continue
            y=Y[kind]
            def fit(end):
                Xt=X.iloc[max(0,end-2500):end];yt=y.iloc[max(0,end-2500):end];m=yt.notna()&(Xt.isna().mean(axis=1)<0.5);Xt=Xt[m];yt=yt[m]
                keep=Xt.columns[Xt.isna().mean()<0.05];Xt=Xt[keep];med=Xt.median();Xt=Xt.fillna(med)
                mu=Xt.mean();sd=Xt.std().replace(0,np.nan);keep=sd.dropna().index;Z=((Xt[keep]-mu[keep])/sd[keep]).clip(-6,6)
                yc=(yt-yt.mean())/yt.std();c=pd.Series(np.abs(Z.values.T@yc.values)/(len(yc)-1),index=Z.columns).sort_values(ascending=False).dropna()
                b=c.index[0];k=np.polyfit(Z[b],yt,1)
                return lambda row:float(np.polyval(k,np.clip((row[b]-mu[b])/sd[b] if pd.notna(row[b]) else 0,-6,6))),b
            n=len(X);hist=[]
            for s0 in range(n-1-260,n-1,21):   # 直近約250日の「その時点で出した予測」の強さ（言い切りの線）
                f,_=fit(s0)
                for j in range(s0,min(s0+21,n-1)): hist.append(abs(f(X.iloc[j])))
            f,b=fit(n-1);p=f(X.iloc[n-1]);thr=float(np.quantile(hist[-250:],0.70))
            # 使う指標の元データが最新の引けまで来ていない時は言い切らない（参考に落とす）
            src=[t for t in US if b.startswith(t.replace("^","").replace("=","").replace("-","")+"_")]
            if b.startswith("sox_spx"): src=["^SOX","^GSPC"]
            if b.startswith("nvda_sox"): src=["NVDA","^SOX"]
            stale=[t for t in src if D[t].index[-1].date()<ses]
            it={"d":str(target),"made":NOW.isoformat(timespec="minutes"),"nm":nm,"kind":kind,"dir":"上" if p>0 else "下",
                "p":round(p*100,2),"thr":round(thr*100,2),"decl":bool(abs(p)>=thr) and not stale,"stale":stale,"feat":b,"feat_v":None if pd.isna(X.iloc[n-1][b]) else round(float(X.iloc[n-1][b]),4),
                "us":str(us_last)}
            L["items"].append(it);made.append(it)
# ── 成績 ──
def perf(xs):
    j=[x for x in xs if x.get("res") in("当たり","ハズレ")]
    run=0
    for x in reversed(j):
        if x["res"]=="ハズレ": run+=1
        else: break
    return {"n":len(j),"hit":sum(x["res"]=="当たり" for x in j),"miss_run":run,"seq":"".join("○" if x["res"]=="当たり" else "×" for x in j[-20:])}
dec=[x for x in L["items"] if x.get("decl")];L["perf"]={"言い切り":perf(dec),"参考も含む全部":perf(L["items"])}
# 予測ごと（銘柄×寄り／終値）の並び。3回続けてハズレはこの単位で数える（検証129と同じ）
L["perf_by"]={f"{nm}・{k}":perf([x for x in dec if x["nm"]==nm and x["kind"]==k]) for nm,(t,ks) in ADOPT.items() for k in ks}
L["perf"]["言い切り"]["miss_run"]=max([v["miss_run"] for v in L["perf_by"].values()] or [0])
L["updatedAt"]=NOW.isoformat(timespec="minutes");L["us_last"]=str(us_last);L["next"]=str(target)
L["rule"]="前夜の米国の終値から、東京の寄り（前日終値→始値）と終値（前日終値→終値）の向きを毎朝固定。言い切り＝予測の強さが直近250日の上位30%。場中の向きは予測出来ない（検証129）ので出さない"
json.dump(L,open(path,"w"),ensure_ascii=False,indent=1)
print("米国の最新の引け",us_last,"／東京の最新",tk_last,"／予測する日",target,"／今",NOW.strftime("%m-%d %H:%M"))
for it in made: print("予測",it["d"],it["nm"],it["kind"],it["dir"],f"{it['p']:+.2f}%","言い切り" if it["decl"] else "参考",it["feat"])
print("成績",L["perf"])
