# 検証114：『警戒点灯』に社会の過熱感・紛争を加えると判定は変わるか（1990年〜で例を増やす）
import yfinance as yf,pandas as pd,numpy as np,io,urllib.request
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
def fred(i):
    import time
    for k in range(4):
        try: r=urllib.request.urlopen(urllib.request.Request(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}&cosd=1988-01-01",headers={"User-Agent":"Mozilla/5.0"}),timeout=180).read();break
        except Exception as e: print("FRED再試行",k,e);time.sleep(20)
    d=pd.read_csv(io.BytesIO(r));d.columns=["d","v"];d["d"]=pd.to_datetime(d.d);d["v"]=pd.to_numeric(d.v,errors="coerce");return d.set_index("d").v.dropna()
sp,vix,oil,tnx,sox=g("^GSPC"),g("^VIX"),g("CL=F"),g("^TNX"),g("^SOX")
hyf,trf=g("VWEHX"),g("VFITX")           # 米ハイイールド債投信÷米国債投信（1991年〜）
hyg,ief=g("HYG"),g("IEF")
# 信用悪化の閾値：HYG÷IEF 20日≤−2% と同じ頻度になるBaa拡大幅を重なる期間で決める
h20=(hyg/ief).pct_change(20)*100;b20=-((hyf/trf).dropna().pct_change(20)*100)
ov=pd.concat([h20,b20],axis=1).dropna();freq=(ov.iloc[:,0]<=-2).mean();thr=ov.iloc[:,1].quantile(1-freq)
print(f"社債悪化の代わり：ハイイールド投信÷国債投信 20日で −{thr:.2f}%以下（HYG≤−2%と同じ頻度 {freq*100:.1f}%）")
D=pd.DataFrame({"sp":sp,"v":vix,"b20":b20}).dropna();D=D[D.index>="1990-01-01"]
D["dd"]=(D.sp/D.sp.rolling(252,min_periods=60).max()-1)*100
alarm=(D.b20>=thr)&(D.dd<=-8)&(D.v>=20)   # 警戒点灯の代わり：社債悪化＋株が高値から−8%以下＋VIX20以上
# 過熱：直前の高値の時点で、S&Pの3年上昇率
r3=(sp/sp.shift(756)-1)*100
# 紛争：地政学リスク指数（Caldara-Iacoviello、月次）と原油の60日変化
gpr=None
try:
    x=pd.read_excel("https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls");x["month"]=pd.to_datetime(x["month"]);gpr=x.set_index("month")["GPR"].dropna()
    print("地政学リスク指数",gpr.index[-1].date(),round(gpr.iloc[-1],1))
except Exception as e: print("GPR取得失敗",e)
o60=(oil/oil.shift(60)-1)*100
ep=[];last=-99
for i in np.where(alarm.values)[0]:
    if i-last>40: ep.append(i)
    last=i
rows=[]
for i in ep:
    t=D.index[i]
    if i+91>len(D): continue
    mn=(D.sp.iloc[i:i+91].min()/D.sp.iloc[i]-1)*100
    pk=D.sp.iloc[max(0,i-252):i+1].idxmax();heat=r3.asof(pk)
    gv=g5=None
    if gpr is not None:
        m=gpr[gpr.index<=t];gv=m.iloc[-3:].max();g5=m.iloc[-63:-3].median()
    oc=o60.asof(t);ty=tnx.asof(t)-tnx.asof(t-pd.Timedelta(days=30));sx=(sox.asof(t)/sox[:t].iloc[-756:].min()-1)*100 if t>pd.Timestamp("1995-01-01") else np.nan
    rows.append(dict(t=t.date(),mn=mn,heat=heat,gr=(gv/g5 if gv else np.nan),oil=oc,ty=ty,dec=t.month==12,f20=(D.sp.iloc[i+20]/D.sp.iloc[i]-1)*100))
R=pd.DataFrame(rows);R["hit"]=R.mn<=-15
print(f"\n警戒点灯の代わり（1990年〜）：{len(R)}回 → 90日内にS&P−15%以上 {R.hit.sum()}/{len(R)}・最安中央値 {R.mn.median():+.1f}%")
for _,r in R.iterrows(): print(f" {r.t} 最安{r.mn:+.1f}% {'★危機' if r.hit else ''}  過熱(高値時3年上昇){r.heat:+.0f}%  紛争(GPR÷5年中央){r.gr:.2f}  原油60日{r.oil:+.0f}%  米10年30日{r.ty:+.2f}pt")
def grp(nm,m):
    a,b=R[m],R[~m]
    print(f"\n■{nm}\n  あり：{len(a)}回 → 危機 {a.hit.sum()}/{len(a)}・最安中央値 {a.mn.median():+.1f}%\n  なし：{len(b)}回 → 危機 {b.hit.sum()}/{len(b)}・最安中央値 {b.mn.median():+.1f}%")
grp("過熱あり（高値時のS&P3年上昇≥+50%）",R.heat>=50)
grp("紛争あり（地政学リスク指数が5年中央の1.3倍以上）",R.gr>=1.3)
grp("原油急騰（60日+20%以上）",R.oil>=20)
grp("過熱あり かつ 紛争あり",(R.heat>=50)&(R.gr>=1.3))
grp("過熱あり または 紛争あり",(R.heat>=50)|(R.gr>=1.3))
grp("金利低下（米10年30日で−0.25pt以下）＝信用悪化と同時なので景気後退型の低下",R.ty<=-0.25)
grp("金利上昇（米10年30日で+0.15pt以上）＝タカ派・インフレ型",R.ty>=0.15)
grp("過熱あり かつ 金利低下",(R.heat>=50)&(R.ty<=-0.25))
d=R[R.dec];print(f"\n12月に点灯した例：{len(d)}回 " + ", ".join(f"{r.t} 20日後{r.f20:+.1f}%・90日内最安{r.mn:+.1f}%" for _,r in d.iterrows()))
# 今
t=sp.index[-1];pk=sp[-252:].idxmax()
print(f"\n今 {t.date()}：直前の高値 {pk.date()} {sp[pk]:.0f}、その時点の3年上昇 {r3.asof(pk):+.0f}%、原油60日 {o60.iloc[-1]:+.0f}%")
if gpr is not None: print(f"  地政学リスク指数 直近3か月最大 {gpr.iloc[-3:].max():.1f} ÷ 5年中央 {gpr.iloc[-63:-3].median():.1f} = {gpr.iloc[-3:].max()/gpr.iloc[-63:-3].median():.2f}")
print(f"  米10年 30日変化 {tnx.iloc[-1]-tnx.asof(tnx.index[-1]-pd.Timedelta(days=30)):+.2f}pt（今 {tnx.iloc[-1]:.2f}%）")
print(f"  今日の代わり判定：HY投信÷国債投信20日 {-b20.iloc[-1]:+.2f}%・S&P高値から {D.dd.iloc[-1]:.1f}%・VIX {vix.iloc[-1]:.1f} → {'点灯' if alarm.iloc[-1] else '未点灯'}")
