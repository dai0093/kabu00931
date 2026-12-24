# 検証100：今の形とバブルとの似かたで絞った「年末から持ち続けて負ける確率」
import yfinance as yf,pandas as pd,numpy as np,json
def g(t):
    d=yf.download(t,start="1960-01-01",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
def feats(p,i):
    v=p.iloc[i];hi=p.iloc[max(0,i-252):i+1].max();lo3=p.iloc[max(0,i-756):i+1].min()
    ma=p.iloc[max(0,i-199):i+1].mean()
    return {"高値から":(v/hi-1)*100,"3年上昇":(hi/lo3-1)*100,"200日線":(v/ma-1)*100,"60日":(v/p.iloc[i-60]-1)*100}
for nm,t in (("日経平均","^N225"),("S&P500","^GSPC")):
    p=g(t);now=feats(p,len(p)-1)
    print(f"\n==== {nm} 今の特徴：",{k:round(v,1) for k,v in now.items()})
    ye=p.groupby(p.index.year).tail(1);ye=ye[(ye.index.month==12)&(ye.index.year<2026)]
    R=[]
    for d in ye.index:
        i=p.index.get_loc(d)
        if i<760: continue
        f=feats(p,i);f["年"]=d.year
        f["6か月"]=(p.iloc[i+126]/p.iloc[i]-1)*100 if i+126<len(p) else np.nan
        f["12か月"]=(p.iloc[i+252]/p.iloc[i]-1)*100 if i+252<len(p) else np.nan
        f["12か月内の最悪"]=(p.iloc[i:i+253].min()/p.iloc[i]-1)*100;R.append(f)
    df=pd.DataFrame(R).set_index("年").dropna(subset=["12か月"])
    # 似ている順（4特徴を標準化した距離）
    k=["高値から","3年上昇","200日線","60日"];z=(df[k]-df[k].mean())/df[k].std();zn=(pd.Series(now)[k]-df[k].mean())/df[k].std()
    df["ずれ"]=np.sqrt(((z-zn)**2).sum(axis=1));s=df.sort_values("ずれ")
    for n in (5,8,12):
        x=s.head(n);print(f"  似ている上位{n}年：12か月後に負け {int((x['12か月']<0).sum())}/{n}、−20%以上の下げを経験 {int((x['12か月内の最悪']<=-20).sum())}/{n}、12か月後 中央値 {x['12か月'].median():+.1f}%")
    print("  上位8年の中身：")
    for y,r in s.head(8).iterrows(): print(f"    {y}年末 ずれ{r['ずれ']:.2f}：高値から{r['高値から']:.0f}% 3年上昇{r['3年上昇']:.0f}% 200日線{r['200日線']:+.0f}% 60日{r['60日']:+.0f}% → 6か月{r['6か月']:+.0f}% 12か月{r['12か月']:+.0f}% 最悪{r['12か月内の最悪']:.0f}%")
    b=df[(df["3年上昇"]>=now["3年上昇"]*0.6)&(df["高値から"]<=-10)]
    print(f"  バブル型（3年で大きく上がった後に−10%以下）{len(b)}年：12か月後に負け {int((b['12か月']<0).sum())}/{len(b)}、中央値 {b['12か月'].median():+.1f}% 該当:{list(b.index)}")
    nb=df[(df["3年上昇"]<now["3年上昇"]*0.6)&(df["高値から"]<=-10)]
    print(f"  非バブル型（−10%以下だが3年の上昇が小さい）{len(nb)}年：12か月後に負け {int((nb['12か月']<0).sum())}/{len(nb)}、中央値 {nb['12か月'].median():+.1f}%")
# 検証76の11局面：年末(12/30相当)から1年持った場合
F=json.load(open("data/forecast_fan.json"));n=F["idx"]["日経平均"];eps=F["episodes"]
nk=g("^N225");a=pd.Timestamp(n["date"]);d0=len(pd.bdate_range(a,"2026-12-30"))-1
out=[]
for e in eps:
    st=pd.Timestamp(e if isinstance(e,str) else e[0]);i=nk.index.get_indexer([st],method="bfill")[0]
    if i+d0+252>=len(nk): continue
    y0=nk.iloc[i+d0];y1=nk.iloc[i+d0+252];mn=nk.iloc[i+d0:i+d0+253].min()
    out.append((str(st.date()),(y1/y0-1)*100,(mn/y0-1)*100))
print(f"\n==== 検証76の局面（今と同じ形）で、年末にあたる日から1年持った場合：{len(out)}局面")
for s,r,m in out: print(f"  {s}起点：1年後 {r:+.0f}% 途中の最悪 {m:.0f}%")
r=[x[1] for x in out];print(f"  1年後に負け {sum(x<0 for x in r)}/{len(r)} 中央値 {np.median(r):+.1f}%  途中で−20%以上 {sum(x[2]<=-20 for x in out)}/{len(out)}")
