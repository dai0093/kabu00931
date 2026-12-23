# 検証104：AI関連株の「同時の小さな下げ」（相関）で、1日の中の急落を早く検知できるか（5分足・60日）
import yfinance as yf,pandas as pd,numpy as np
B={"6857.T":"アドバンテスト","285A.T":"キオクシア","4062.T":"イビデン","5803.T":"フジクラ","8035.T":"東京エレクトロン","9984.T":"ソフトバンクG","200A.T":"半導体ETF"}
C={}
for t in B:
    d=yf.download(t,period="60d",interval="5m",progress=False,auto_adjust=False)
    d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];s=d.Close.dropna()
    s.index=s.index.tz_convert("Asia/Tokyo");C[B[t]]=s
P=pd.DataFrame(C).dropna(how="all").ffill();P=P[P.index.time<pd.Timestamp("15:31").time()]
day=P.index.date
R3=P.pct_change(3)*100  # 15分の変化
R3[pd.Series(day,index=P.index)!=pd.Series(day,index=P.index).shift(3)]=np.nan  # 日をまたがない
bask=P.div(P.groupby(day).transform("first")).mean(axis=1)  # その日の寄りを1とした平均
def fut_min(i,n=24):  # その後2時間で平均がさらに何%下げたか
    seg=bask.iloc[i:i+n+1];seg=seg[seg.index.date==bask.index[i].date()]
    return (seg.min()/seg.iloc[0]-1)*100 if len(seg)>1 else np.nan
for need,th,mth in ((5,-1.0,-1.2),(5,-0.8,-1.0),(6,-1.0,-1.2),(4,-1.2,-1.5)):
    cnt=(R3<=th).sum(axis=1);sig=(cnt>=need)&(R3.mean(axis=1)<=mth)
    ev=[];last=None
    for t,v in sig.items():
        if v and (last is None or t.date()!=last.date() or (t-last).seconds>3600): ev.append(t)
        if v: last=t
    fm=[fut_min(P.index.get_loc(t)) for t in ev];base=[fut_min(i) for i in range(0,len(P),6)]
    hit=np.mean([x<=-2 for x in fm if x==x])*100 if ev else 0;bh=np.mean([x<=-2 for x in base if x==x])*100
    print(f"\n== {need}銘柄以上が15分で{th}%以下、かつ平均{mth}%以下：{len(ev)}回（60日）")
    print(f"   その後2時間でさらに−2%以上下げた {hit:.0f}%（ふだん{bh:.0f}%）")
    print("   日時:",", ".join(t.strftime("%m/%d %H:%M") for t in ev[-25:]))
# 急落した日（平均がその日の高値から−5%以上）に、最初の検知は高値から何分後か
print("\n== 急落した日：平均の高値の時刻と、検知の時刻（5銘柄・−1.0%・平均−1.2%）")
cnt=(R3<=-1.0).sum(axis=1);sig=(cnt>=5)&(R3.mean(axis=1)<=-1.2)
for d0,g in bask.groupby(day):
    hi=g.max();lo=g[g.idxmax():].min();dd=(lo/hi-1)*100
    if dd<=-5:
        s=sig[(sig.index.date==d0)&(sig.index>=g.idxmax())];first=s[s].index.min() if s.any() else None
        lv=g.loc[first] if first is not None else None
        print(f"  {d0} 高値{g.idxmax().strftime('%H:%M')} 高値から安値{dd:.1f}% → 検知 {first.strftime('%H:%M') if first is not None else 'なし'}"+(f"（その時点で高値から{(lv/hi-1)*100:.1f}%、残りの下げ{(lo/lv-1)*100:.1f}%）" if lv is not None else ""))
