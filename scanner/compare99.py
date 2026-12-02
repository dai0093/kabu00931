# 検証99：12月末に手仕舞い（現金）vs 持ち続け。年末からの1・3・6・12か月の騰落で比較
import yfinance as yf,pandas as pd,numpy as np
def g(t,s="1950-01-01"):
    d=yf.download(t,start=s,progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
A={"日経平均":"^N225","S&P500":"^GSPC","米REIT(IYR)":"IYR","J-REIT(1343)":"1343.T","日本国債(2510)":"2510.T"}
H={"1か月":21,"3か月":63,"6か月":126,"12か月":252}
for nm,t in A.items():
    p=g(t);hi=p.rolling(252,min_periods=60).max()
    ye=p.groupby(p.index.year).tail(1);ye=ye[ye.index.month==12]
    rows=[]
    for d,v in ye.items():
        i=p.index.get_loc(d);r={"年":d.year,"高値から":(v/hi.loc[d]-1)*100}
        for k,n in H.items(): r[k]=(p.iloc[i+n]/v-1)*100 if i+n<len(p) else np.nan
        seg=p.iloc[i:i+127];r["6か月内の最悪"]=(seg.min()/v-1)*100;rows.append(r)
    df=pd.DataFrame(rows).set_index("年")
    print(f"\n==== {nm}（{df.index[0]}年末〜{df.index[-1]}年末、{len(df)}回）")
    def summ(x,lab):
        s=f"  {lab}（{len(x)}回）"
        for k in H:
            c=x[k].dropna()
            if len(c): s+=f"\n     {k}後：上がった {int((c>0).sum())}/{len(c)}回 中央値 {c.median():+.1f}% 平均 {c.mean():+.1f}% 最悪 {c.min():+.1f}%"
        c=x["6か月内の最悪"];s+=f"\n     6か月内に−10%以上下げた {int((c<=-10).sum())}/{len(c)}回"
        print(s)
    summ(df,"全ての年")
    sim=df[df["高値から"]<=-10];summ(sim,"今と似た年（年末に高値から−10%以下）")
    if len(sim): print("     該当年:",", ".join(f"{y}({v:.0f}%→12か月{df.loc[y,'12か月']:+.0f}%)" if not np.isnan(df.loc[y,'12か月']) else f"{y}({v:.0f}%)" for y,v in sim["高値から"].items()))
    # 5年区間ごと（全ての年、6か月後）
    bl=[]
    for y0 in range(int(df.index[0])//5*5,2030,5):
        c=df.loc[(df.index>=y0)&(df.index<y0+5),"6か月"].dropna()
        if len(c): bl.append(f"{y0}-{y0+4}:{int((c>0).sum())}/{len(c)} 中央値{c.median():+.0f}%")
    print("  5年区間ごと（6か月後に上がった回数）：","／".join(bl))
    win=sum(1 for b in bl if int(b.split(":")[1].split("/")[0])*2>int(b.split("/")[1].split(" ")[0]))
    print(f"  持ち続けが勝った区間（過半数で上昇）{win}/{len(bl)}")
print("\n今年の年末の位置（今日時点）：日経",round((g('^N225','2025-01-01').iloc[-1]/g('^N225','2025-01-01').tail(252).max()-1)*100,1),"%")
