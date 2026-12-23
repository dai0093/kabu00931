# 検証120：11月の予測4本はなぜ外れたか。①SOXの予測のずれ ②βのずれ ③個別の揺れを幅に入れていない ④何も使わない単純な幅との比較
import yfinance as yf,pandas as pd,numpy as np,json
def g(t,per="max"):
    d=yf.download(t,period=per,progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
O=json.load(open("data/old_stock_fan_1125.json"));F=json.load(open("data/forecast_fan_first.json"))
sx=g("^SOX");nk=g("^N225");etf=g("200A.T","2y")
P={"キオクシア":g("285A.T","2y"),"イビデン":g("4062.T","2y"),"アドバンテスト":g("6857.T","2y")}
END="2026-12-15"
# SOX：11/25の東京に効くのは11/24の米国終値。12/15の東京に効くのは12/14の米国終値
s0,s1=sx[:"2026-11-24"].iloc[-1],sx[:"2026-12-14"].iloc[-1];sxr=np.log(s1/s0)
print(f"SOX 11/24 {s0:,.0f} → 12/14 {s1:,.0f}：{(s1/s0-1)*100:+.1f}%")
ep=O["episodes"];print("使った過去の局面",len(ep),"：",ep)
for n,p in P.items():
    f=O["stocks"][n]["first"];b=O["stocks"][n]["beta"];p0=f["p0"];a=p[END:END].iloc[0] if END in p.index.strftime("%Y-%m-%d") else p[:END].iloc[-1]
    k=len(p["2026-11-25":END])-1
    act=np.log(a/p0);med=np.log(f["p50"][k]/p0);soxmed=med/b
    print(f"\n■{n}：11/25 {p0:,} → 12/15 {a:,.0f}（{(a/p0-1)*100:+.1f}%）・予測の真ん中 {f['p50'][k]:,}（{(f['p50'][k]/p0-1)*100:+.1f}%）・β {b}")
    print(f"  予測が見込んだSOX：{(np.exp(soxmed)-1)*100:+.1f}%／実際のSOX：{(np.exp(sxr)-1)*100:+.1f}%")
    # 分解（対数）：実績 = 予測の真ん中 + β×(実際SOX−予測SOX) + βのずれ×実際SOX + 個別
    r=np.log(p).diff();x=np.log(sx).diff().shift(1).reindex(r.index);e=np.log(etf).diff().reindex(r.index)
    d=pd.concat([r,x,e],axis=1).dropna();d=d[d.index<"2026-11-25"].iloc[-120:]
    b_same=float(np.cov(d.iloc[:,0],d.iloc[:,2])[0,1]/np.var(d.iloc[:,2]))
    res=d.iloc[:,0]-b*d.iloc[:,1];idio=res.std()
    A=med; B=b*(sxr-soxmed); rest=act-A-B
    print(f"  分解（%pt）：予測の真ん中 {A*100:+.1f}・SOXの読み違い×β {B*100:+.1f}・残り（βのずれ＋個別） {rest*100:+.1f} ＝ 実績 {act*100:+.1f}")
    print(f"  個別の揺れ：前夜SOXで説明できない日々の揺れ {idio*100:.1f}%/日 → {k}営業日で {idio*np.sqrt(k)*100:.1f}%。予測の50%幅（p25〜p75）の半分は {(np.log(f['p75'][k]/f['p25'][k])/2)*100:.1f}%")
    print(f"  当日の日経半導体ETFに対するβ {b_same:.2f}（予測は前夜SOXに対する{b}）")
    # ④ 単純な幅：その銘柄の過去の k日騰落の25〜75%（11/25より前）
    lp=np.log(p[:"2026-11-24"]);hk=(lp.shift(-k)-lp).dropna()
    lo,hi=np.percentile(hk,[25,75]);inside=0;tot=0
    for j,(dt,v) in enumerate(p["2026-11-26":END].items(),1):
        hj=(lp.shift(-j)-lp).dropna();l,h=np.percentile(hj,[25,75]);tot+=1;inside+=l<=np.log(v/p0)<=h
    print(f"  ④何も使わない単純な50%幅（自分の過去の同じ日数の騰落）：{tot}日中 {inside}日が幅の中（予測は {sum(1 for j,(dt,v) in enumerate(p['2026-11-26':END].items(),1) if f['p25'][j]<=v<=f['p75'][j])}日）")
# 日経
d=F["idx"]["日経平均"];q=d["q"];dates=d["dates"];p0=d["last"]
ins=sum(1 for j,dt in enumerate(dates[1:],1) if dt in nk.index.strftime("%Y-%m-%d") and q["p10"][j]<=nk[dt]<=q["p90"][j])
lp=np.log(nk[:"2026-11-19"]);inside=tot=0
for j,dt in enumerate(dates[1:],1):
    if dt>END or dt not in nk.index.strftime("%Y-%m-%d"): continue
    hj=(lp.shift(-j)-lp).dropna();l,h=np.percentile(hj,[10,90]);tot+=1;inside+=l<=np.log(nk[dt]/p0)<=h
print(f"\n■日経（11/20起点）：予測の80%幅に入った日 {ins}／単純な80%幅（過去全日の同じ日数の騰落）に入った日 {inside}/{tot}")
print(f"  予測の真ん中 12/15 {q['p50'][dates.index('2026-12-15')]:,}・実績 {nk['2026-12-15']:,.0f}")
