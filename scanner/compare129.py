# 検証129：検証126のやり直し。Yahooの先物日足（NIY=F等）は62%が壊れ、6%は東京の寄り後の値を含む（検証128）ため、
#   先物（=F）とビットコインを外す。米国株・金利・為替・アジア株の終値（東京の寄り前に確定）だけを使う。採用基準は検証126と同じ。
# ─ 採用基準（結果を見る前に固定。あとから変えない）────────────────
#  予測は3種類：①寄り（前日終値→当日始値）②終値（前日終値→当日終値）③寄り→引け
#  毎日、その日より前のデータだけで学習（月1回学習し直し・ウォークフォワード）。前半／後半には分けない。
#  基準A：向きの当たり率が「いつも上」と「単独で一番良い指標」の両方を2ポイント以上上回る（2014年〜全期間）
#  基準B：2026年10月1日以降でも「いつも上」を上回る
#  基準C：言い切る日（予測の強さが直近250日の上位30%）の当たり率が65%以上、
#         かつ言い切った日の並びで「3回連続ハズレ」の発生が250回あたり3回以下
#         （追加・実データを見る前に決定：言い切った日が100日以上、かつ二項検定 p<0.01。乱数の試運転で、
#          22日だけの言い切りが77%当たって通ってしまったため）
#  3つとも満たした予測だけを毎朝の予測に使う。満たさないものは使わない。
# ────────────────────────────────────────────────
import yfinance as yf,pandas as pd,numpy as np,json,warnings,time,sys
from scipy.stats import binomtest
warnings.filterwarnings("ignore")
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor
T0=time.time()
TARGETS={"日経平均":"^N225","イビデン":"4062.T","アドバンテスト":"6857.T","東エレク":"8035.T","SBG":"9984.T","フジクラ":"5803.T","キオクシア":"285A.T"}
PX=["^GSPC","^NDX","^DJI","^SOX","^RUT","SMH","NVDA","AVGO","ORCL","MU","AMD","TSM","ASML","MSFT","META","AMZN","GOOGL",
    "HYG","LQD","KRE","XLF","TLT","JPY=X","DX-Y.NYB","^KS11","^HSI","^TWII"]
LV=["^VIX","^TNX","^FVX","^IRX"]
ONLY=sys.argv[1] if len(sys.argv)>1 else None
if ONLY: TARGETS={ONLY:TARGETS[ONLY]}
ALL=list(dict.fromkeys(list(TARGETS.values())+["^N225"]+PX+LV))
def dl(t):
    for _ in range(3):
        try:
            d=yf.download(t,period="max",progress=False,auto_adjust=True)
            if len(d): d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];d.index=pd.to_datetime(d.index).tz_localize(None);return d
        except Exception as e: print("dl err",t,e)
        time.sleep(2)
    return pd.DataFrame()
D={t:dl(t) for t in ALL}
for t in ALL:
    d=D[t];print(f"{t:10s} {len(d):6d}日 {d.index[0].date() if len(d) else '-'}〜{d.index[-1].date() if len(d) else '-'}")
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
EXT={}
for t in PX:
    if len(D[t]): EXT[t]=px_feats(D[t]["Close"],t.replace("^","").replace("=","").replace("-",""))
for t in LV:
    if len(D[t]): EXT[t]=lv_feats(D[t]["Close"],t.replace("^",""))
def asof(df,idx,maxgap=6):
    # 東京の日付tには、tより前の日付（米国の前夜まで）の値だけを使う
    s=df.index.values;pos=np.searchsorted(s,idx.values,side="left")-1
    ok=pos>=0;out=pd.DataFrame(np.nan,index=idx,columns=df.columns)
    v=df.values;pp=np.where(ok,pos,0);vals=v[pp];vals[~ok]=np.nan
    gap=(idx.values-s[pp]).astype("timedelta64[D]").astype(int);vals[gap>maxgap]=np.nan
    out.loc[:,:]=vals;return out
NK=D["^N225"]
def build(tkr):
    d=D[tkr].copy();d=d[d["Close"]>0];idx=d.index
    X=pd.concat([asof(EXT[t],idx) for t in EXT],axis=1)
    own=px_feats(d["Close"],"own").shift(1)
    own["own_gapprev"]=(d["Open"]/d["Close"].shift(1)-1).shift(1)
    own["own_oc_prev"]=(d["Close"]/d["Open"]-1).shift(1)
    if tkr!="^N225":
        nk=asof(px_feats(NK["Close"],"nk"),idx);own=pd.concat([own,nk],axis=1)  # 前日までの日経（当日を含まない）
    X=pd.concat([X,own],axis=1)
    # 先物の窓：CME日経先物（朝7時ごろの値）÷ 前日の日経終値
    if "NIY=F" in D and len(D["NIY=F"]):
        niy=asof(D["NIY=F"][["Close"]],idx)["Close"];nkc=asof(NK[["Close"]],idx)["Close"]
        X["niy_gap"]=niy/nkc-1
    # 組み合わせ（あらかじめ決めた差）
    g=lambda a:X.get(a)
    for a,b,n in (("SOX_r1","GSPC_r1","sox_spx1"),("SOX_r5","GSPC_r5","sox_spx5"),("NVDA_r1","SOX_r1","nvda_sox1"),
                  ("HYG_r5","LQD_r5","credit5"),("HYG_r20","LQD_r20","credit20"),("KRE_r20","GSPC_r20","kre_spx20"),("ORCL_r1","NVDA_r1","orcl_nvda1")):
        if g(a) is not None and g(b) is not None: X[n]=X[a]-X[b]
    X["dow"]=idx.dayofweek;X["dec"]=(idx.month==12).astype(float)
    Y={"寄り":d["Open"]/d["Close"].shift(1)-1,"終値":d["Close"].pct_change(),"寄り引け":d["Close"]/d["Open"]-1}
    return X,Y,d
def walk(X,y,kind,start="2008-01-01",min_train=750,step=21,hgb_step=63):
    X=X.loc[X.index>=start].copy();y=y.reindex(X.index)
    if kind=="寄り引け":
        X["gap_today"]=(D_cur["Open"]/D_cur["Close"].shift(1)-1).reindex(X.index)  # 寄りの時点で分かる
    n=len(X);P={m:pd.Series(np.nan,index=X.index) for m in ("単独","線形","組合せ","木","合議")};SEL={}
    i=min_train;hgb=None
    while i<n:
        tr=slice(0,i);te=slice(i,min(i+step,n))
        Xt=X.iloc[tr];yt=y.iloc[tr];m=yt.notna();Xt=Xt[m];yt=yt[m]
        Xt=Xt.iloc[-2500:];yt=yt.iloc[-2500:]   # 直近約10年
        keep=Xt.columns[Xt.isna().mean()<0.05];Xt=Xt[keep];med=Xt.median();Xt=Xt.fillna(med)
        mu=Xt.mean();sd=Xt.std().replace(0,np.nan);keep=sd.dropna().index;Z=((Xt[keep]-mu[keep])/sd[keep]).clip(-6,6)
        yc=(yt-yt.mean())/yt.std();c=pd.Series(np.abs(Z.values.T@yc.values)/(len(yc)-1),index=Z.columns).sort_values(ascending=False).dropna()
        top=list(c.index[:40]);t12=top[:12];SEL[X.index[i]]=top[:8]
        Xe=X.iloc[te][keep].fillna(med[keep]);Ze=((Xe-mu[keep])/sd[keep]).clip(-6,6)
        # 単独：一番効いた指標1つ
        b=top[0];k=np.polyfit(Z[b],yt,1);P["単独"].iloc[te]=np.polyval(k,Ze[b])
        r=RidgeCV(alphas=np.logspace(-1,4,12)).fit(Z[top],yt);P["線形"].iloc[te]=r.predict(Ze[top])
        def combos(A):
            C={}
            for a in range(len(t12)):
                for bb in range(a+1,len(t12)): C[f"{t12[a]}*{t12[bb]}"]=A[t12[a]]*A[t12[bb]]
            hv=(A["VIX_lv"]>0.5).astype(float) if "VIX_lv" in A else 0
            for a in t12: C[f"{a}|VIX高"]=A[a]*hv
            return pd.DataFrame(C,index=A.index)
        Ct=combos(Z);Ce=combos(Ze)
        r2=RidgeCV(alphas=np.logspace(-1,4,12)).fit(pd.concat([Z[top],Ct],axis=1),yt);P["組合せ"].iloc[te]=r2.predict(pd.concat([Ze[top],Ce],axis=1))
        if hgb is None or (i-min_train)%hgb_step==0:
            h60=list(c.index[:60]);hgb=(HistGradientBoostingRegressor(max_iter=200,learning_rate=0.05,max_leaf_nodes=15,min_samples_leaf=50,l2_regularization=1.0,random_state=0).fit(Z[h60],yt),h60)
        P["木"].iloc[te]=hgb[0].predict(Ze[hgb[1]])
        i+=step
    sdn=lambda s:s/s.rolling(250,min_periods=60).std()
    P["合議"]=(sdn(P["組合せ"])+sdn(P["木"]))/2
    return P,SEL
def score(pred,y,frm,to=None):
    s=pd.concat([pred,y],axis=1).dropna();s.columns=["p","y"];s=s[s.y!=0]
    s=s[s.index>=frm]
    if to: s=s[s.index<=to]
    if len(s)==0: return None
    hit=(np.sign(s.p)==np.sign(s.y));up=(s.y>0).mean()
    # 言い切る日：予測の強さが直近250日（過去の予測）の上位30%
    a=pred.abs();thr=a.rolling(250,min_periods=120).quantile(0.70).shift(1).reindex(s.index)
    dec=s.p.abs()>=thr
    hd=hit[dec];seq=(~hd).astype(int).values
    run=0;runs3=0;mx=0
    for v in seq:
        run=run+1 if v else 0;mx=max(mx,run)
        if run==3: runs3+=1
    return dict(n=len(s),hit=hit.mean(),up=up,ndec=int(dec.sum()),hitdec=hd.mean() if len(hd) else np.nan,pdec=binomtest(int(hd.sum()),len(hd),0.5,alternative='greater').pvalue if len(hd) else 1.0,runs3=runs3,
                runs3_250=runs3/max(len(hd),1)*250,maxrun=mx,meanret_up=s.y[s.p>0].mean(),meanret_dn=s.y[s.p<0].mean())
OUT={}
for nm,tkr in TARGETS.items():
    if len(D[tkr])<400: print("データ不足",nm);continue
    X,Y,D_cur=build(tkr)
    st="2008-01-01" if len(D[tkr])>3000 else str(D[tkr].index[0].date())
    mt=750 if len(D[tkr])>3000 else 250
    print(f"\n■{nm}（指標 {X.shape[1]}個）")
    for kind,y in Y.items():
        P,SEL=walk(X,y,kind,start=st,min_train=mt)
        frm="2014-01-01" if mt==750 else str(P["線形"].dropna().index[0].date())
        res={m:score(P[m],y,frm) for m in P};rec={m:score(P[m],y,"2026-10-01") for m in P}
        always=res["線形"]["up"] if res["線形"] else np.nan;always_r=rec["線形"]["up"] if rec["線形"] else np.nan
        print(f" ［{kind}］ 採点 {frm}〜：いつも上 {always:.1%}／10月以降 いつも上 {always_r:.1%}")
        for m in P:
            a,b=res[m],rec[m]
            if not a: continue
            A=a["hit"]>=max(always,res["単独"]["hit"])+0.02 if m!="単独" else a["hit"]>=always+0.02
            B=b is not None and b["hit"]>always_r
            C=a["hitdec"]>=0.65 and a["runs3_250"]<=3 and a["ndec"]>=100 and a["pdec"]<0.01
            ok="採用" if (A and B and C) else "不採用"
            print(f"  {m:4s} 当たり {a['hit']:.1%}（{a['n']}日）｜言い切り {a['hitdec']:.1%}（{a['ndec']}日）3連続ハズレ {a['runs3']}回（250回あたり{a['runs3_250']:.1f}）最長{a['maxrun']}"
                  f"｜10月以降 {b['hit'] if b else float('nan'):.1%}（{b['n'] if b else 0}日）言い切り {b['hitdec'] if b else float('nan'):.1%}（{b['ndec'] if b else 0}日）最長{b['maxrun'] if b else 0}"
                  f"｜A{'○' if A else '×'}B{'○' if B else '×'}C{'○' if C else '×'} → {ok}")
            OUT.setdefault(nm,{}).setdefault(kind,{})[m]=dict(all=a,rec=b,ok=ok)
        last=list(SEL)[-1];print(f"  効いた指標（最新の学習 {last.date()}）：{', '.join(SEL[last])}")
        # 10月以降の毎日（組合せ・合議）
        if nm=="日経平均":
            s=pd.concat([P["合議"],P["組合せ"],y],axis=1).dropna();s=s[s.index>="2026-10-01"];s.columns=["合議","組合せ","実績"]
            print("  10月以降の毎日（○＝向きが当たり）："+" ".join(f"{d.strftime('%m/%d')}{'○' if np.sign(r.合議)==np.sign(r.実績) else '×'}" for d,r in s.iterrows()))
    print(f"  経過 {time.time()-T0:.0f}秒")
def conv(o):
    if isinstance(o,dict): return {k:conv(v) for k,v in o.items()}
    if isinstance(o,(np.floating,float)): return None if np.isnan(o) else round(float(o),4)
    if isinstance(o,np.integer): return int(o)
    return o
json.dump(conv(OUT),open(f"data/compare129_{list(TARGETS)[0]}.json","w"),ensure_ascii=False,indent=1)
print("完了",f"{time.time()-T0:.0f}秒")
