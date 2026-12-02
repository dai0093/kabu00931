# 検証101：年末に売って年始に買い戻す vs 持ち続け（差＝売ってから買い戻すまでの値動き）
import yfinance as yf,pandas as pd,numpy as np
A={"日経平均":"^N225","S&P500":"^GSPC","米REIT(IYR)":"IYR","J-REIT(1343)":"1343.T","日本国債(2510)":"2510.T","日経ETF(1321)":"1321.T"}
for nm,t in A.items():
    d=yf.download(t,start="1965-01-01",progress=False,auto_adjust=False)[["Open","Close"]];d.columns=["O","C"];d.index=pd.to_datetime(d.index).tz_localize(None);d=d.dropna()
    d=d[d.O>0]
    hi=d.C.rolling(252,min_periods=60).max()
    R=[]
    for y in sorted(set(d.index.year)):
        a=d[(d.index.year==y)&(d.index.month==12)];b=d[(d.index.year==y+1)&(d.index.month==1)]
        if len(a)==0 or len(b)<5: continue
        c0=a.C.iloc[-1]
        R.append({"年":y,"高値から":(c0/hi.loc[a.index[-1]]-1)*100,"始値":(b.O.iloc[0]/c0-1)*100,"終値1日目":(b.C.iloc[0]/c0-1)*100,"5日目":(b.C.iloc[4]/c0-1)*100})
    df=pd.DataFrame(R).set_index("年")
    # 始値が終値と同じ（データ欠落）年は始値の集計から除く
    op=df["始値"][(df["始値"]-df["終値1日目"]).abs()>1e-9] if nm!="日経平均" or True else df["始値"]
    print(f"\n==== {nm}（{df.index[0]}→{df.index[-1]+1}年、{len(df)}回）")
    for k,s in (("年始1日目の始値で買い戻し",op),("年始1日目の終値で買い戻し",df["終値1日目"]),("年始5日目の終値で買い戻し",df["5日目"])):
        if len(s)<3: print(f"  {k}：データ不足");continue
        print(f"  {k}（{len(s)}回）：持ち続けが有利 {int((s>0).sum())}/{len(s)}回、差の中央値 {s.median():+.2f}% 平均 {s.mean():+.2f}% 最大の上げ {s.max():+.1f}% 最大の下げ {s.min():+.1f}%")
    sim=df[df["高値から"]<=-10]
    if len(sim):
        s=sim["5日目"];print(f"  今と似た年（年末に高値から−10%以下）{len(s)}回・5日目：持ち続けが有利 {int((s>0).sum())}/{len(s)}、中央値 {s.median():+.2f}%")
    bl=[]
    for y0 in range(int(df.index[0])//10*10,2030,10):
        s=df.loc[(df.index>=y0)&(df.index<y0+10),"終値1日目"]
        if len(s): bl.append(f"{y0}年代:{int((s>0).sum())}/{len(s)}")
    print("  10年ごと（1日目終値・持ち続けが有利）：","／".join(bl))
    print("  直近10回（1日目終値の差）：",", ".join(f"{y}→{v:+.1f}%" for y,v in df["終値1日目"].tail(10).items()))
