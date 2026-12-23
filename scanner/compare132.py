# 検証132：検証131の点検（データの異常・逆指値の滑り0.2%・10年ごとの年率）。元は検証131：数週間で積み上がる損失の上限を、予測を使わずに決められるか（日経平均、1990年〜）
# 採用基準（結果を見る前に固定）
#  ① 4週間（20営業日）の最悪の損失が、持ち続けた場合の半分以下
#  ② 年率リターンが持ち続けた場合より1ポイント以上悪くならない
#  ③ 1990年代・2000年代・2010年代・2020年代のどの10年でも、20日の最悪の損失が持ち続けより小さい
#  ④ 今回（2026/6/25の高値〜今）でも、持ち続けより損失が小さい
# ルール：R1 毎日−1.5%の逆指値（売れた日は大引けで買い戻す・既存）
#         R2 高値から−X%（終値）で売り、終値がY日移動平均を上回ったら買い直す
#         R3 R1とR2の組み合わせ
import yfinance as yf,pandas as pd,numpy as np,urllib.request
d=yf.download("^N225",period="max",progress=False,auto_adjust=True);d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns]
d.index=pd.to_datetime(d.index).tz_localize(None);d=d.dropna(subset=["Close","Open","Low"])
try:  # Yahooは日が抜ける（12/15）。公式CSVで上書き
    t=urllib.request.urlopen(urllib.request.Request("https://indexes.nikkei.co.jp/nkave/historical/nikkei_stock_average_daily_jp.csv",headers={"User-Agent":"Mozilla/5.0"}),timeout=30).read().decode("shift_jis","ignore")
    R=[]
    for ln in t.splitlines()[1:]:
        c=[x.strip().strip('"') for x in ln.split(",")]
        if len(c)>=5 and "/" in c[0]:
            try: R.append((pd.Timestamp(c[0].replace("/","-")),float(c[2]),float(c[3]),float(c[4]),float(c[1])))
            except: pass
    o=pd.DataFrame(R,columns=["d","Open","High","Low","Close"]).set_index("d");d=pd.concat([d[~d.index.isin(o.index)][["Open","High","Low","Close"]],o]).sort_index()
    print("公式CSVで上書き",len(o),"日")
except Exception as e: print("公式CSVなし",e)
d=d[d.index>="1989-01-01"];d=d[(d.Open>0)&(d.Low>0)]
C,O,L=d.Close.values,d.Open.values,d.Low.values;n=len(d)
def sim(stop=None,X=None,Y=None,slip=0.0):
    eq=np.ones(n);inpos=True;peak=C[0];ma=pd.Series(C).rolling(Y).mean().values if Y else None;trades=0
    for i in range(1,n):
        r=1.0
        if inpos:
            if stop is not None:
                sp=C[i-1]*(1-stop)
                if O[i]<=sp: r=O[i]*(1-slip)/C[i-1];trades+=1     # 寄りで売れる→大引けで買い直す（その日の残りは持たない）
                elif L[i]<=sp: r=sp*(1-slip)/C[i-1];trades+=1
                else: r=C[i]/C[i-1]
            else: r=C[i]/C[i-1]
        eq[i]=eq[i-1]*r
        if X is not None:
            if inpos:
                peak=max(peak,C[i])
                if C[i]<=peak*(1-X): inpos=False;trades+=1
            else:
                if C[i]>ma[i]: inpos=True;peak=C[i];trades+=1
    return pd.Series(eq,index=d.index),trades
def stats(e,frm=None,to=None):
    s=e[(e.index>=frm) if frm else slice(None)];s=s[s.index<=to] if to else s
    w20=(s/s.shift(20)-1).min();w60=(s/s.shift(60)-1).min();mdd=(s/s.cummax()-1).min()
    yrs=(s.index[-1]-s.index[0]).days/365.25;cagr=(s.iloc[-1]/s.iloc[0])**(1/yrs)-1
    return w20,w60,mdd,cagr
# データの異常
g=d.Open/d.Close.shift(1)-1;lw=d.Low/d.Open-1
for a,z in (("1989","1999"),("2000","2009"),("2010","2019"),("2020","2026")):
    m=(d.index>=a)&(d.index<=z+"-12-31")
    print(f"{a}年代：始値＝前日終値の日 {(g[m].abs()<1e-9).mean():.0%}｜安値＝始値の日 {(lw[m].abs()<1e-9).mean():.0%}｜安値が始値より5%以上下 {(lw[m]<-0.05).mean():.1%}｜逆指値の発動 {((d.Low[m]/d.Close.shift(1)[m]-1)<=-0.015).mean():.0%}")
print()
for slip in (0.0,0.002,0.005):
    for nm,kw in (("R1 逆指値−1.5%",{"stop":0.015}),("R3 逆指値＋−10%/50日線",{"stop":0.015,"X":0.10,"Y":50}),("R2 −10%売り/50日線",{"X":0.10,"Y":50}),("持ち続け",{})):
        e,_=sim(slip=slip,**kw)
        yr=lambda a,z:(lambda s:(s.iloc[-1]/s.iloc[0])**(365.25/max((s.index[-1]-s.index[0]).days,1))-1)(e[(e.index>=a)&(e.index<=z)])
        print(f"滑り{slip:.1%} {nm:20s} 年率 全期間 {yr('1989','2027'):+.1%}｜90年代 {yr('1990','1999-12-31'):+.1%}｜00年代 {yr('2000','2009-12-31'):+.1%}｜10年代 {yr('2010','2019-12-31'):+.1%}｜20年代 {yr('2020','2027'):+.1%}｜20日最悪 {(e/e.shift(20)-1).min():+.1%}")
    print()
raise SystemExit
rules={"持ち続け":{}, "R1 逆指値−1.5%":{"stop":0.015}}
for X in (0.05,0.07,0.10,0.15):
    for Y in (20,50):
        rules[f"R2 −{int(X*100)}%売り/{Y}日線で買い"]={"X":X,"Y":Y}
        rules[f"R3 逆指値＋−{int(X*100)}%/{Y}日線"]={"stop":0.015,"X":X,"Y":Y}
E={k:sim(**v) for k,v in rules.items()}
b=stats(E["持ち続け"][0])
print(f"\n■全期間 {d.index[0].date()}〜{d.index[-1].date()}（20日＝約4週間）")
dec=[("1990","1999"),("2000","2009"),("2010","2019"),("2020","2026")]
bd={a:stats(E["持ち続け"][0],a+"-01-01",z+"-12-31") for a,z in dec}
cur0,cur1="2026-06-25",None
bc=E["持ち続け"][0];bcur=bc[bc.index>=cur0];bcur=bcur.iloc[-1]/bcur.iloc[0]-1
for k,(e,tr) in E.items():
    w20,w60,mdd,cagr=stats(e);yrs=(e.index[-1]-e.index[0]).days/365.25
    c=e[e.index>=cur0];cur=c.iloc[-1]/c.iloc[0]-1
    okd=all(stats(e,a+"-01-01",z+"-12-31")[0]>bd[a][0] for a,z in dec)
    A=w20>=b[0]/2;Bc=cagr>=b[3]-0.01;D=cur>bcur
    print(f"{k:22s} 20日最悪 {w20:+.1%}｜60日最悪 {w60:+.1%}｜最大の落ち込み {mdd:+.1%}｜年率 {cagr:+.1%}｜売買 {tr/yrs:.0f}回/年｜今回(6/25〜) {cur:+.1%}"
          +("" if k=="持ち続け" else f"｜①{'○' if A else '×'}②{'○' if Bc else '×'}③{'○' if okd else '×'}④{'○' if D else '×'} → {'採用' if (A and Bc and okd and D) else '不採用'}"))
print("\n■10年ごとの20日最悪（持ち続け／R1／R3 −7%/20日線／R3 −10%/50日線）")
for a,z in dec:
    print(f" {a}年代：",*[f"{stats(E[k][0],a+'-01-01',z+'-12-31')[0]:+.1%}" for k in ("持ち続け","R1 逆指値−1.5%","R3 逆指値＋−7%/20日線","R3 逆指値＋−10%/50日線")])
# 今回の局面で各ルールがいつ売ったか
print("\n■今回（6/25〜）の動き：R2 −7%/20日線")
eq,_=sim(X=0.07,Y=20);s=d.Close[d.index>="2026-06-01"];inpos=True;pk=s.iloc[0];ma=d.Close.rolling(20).mean()
for t,c in s.items():
    if inpos:
        pk=max(pk,c)
        if c<=pk*0.93: print(f"  {t.date()} 売り {c:,.0f}円（高値{pk:,.0f}から−7%）");inpos=False
    elif c>ma[t]: print(f"  {t.date()} 買い直し {c:,.0f}円");inpos=True;pk=c
print(f"  今 {'持っている' if inpos else '売ったまま'}（{s.index[-1].date()} {s.iloc[-1]:,.0f}円）")
