# 検証109：11月の予測が上に外れた原因の調査
import yfinance as yf,pandas as pd,numpy as np,requests,io
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
sp=g("^GSPC");sx=g("^SOX").reindex(sp.index).ffill();vx=g("^VIX").reindex(sp.index).ffill();nk=g("^N225")
r=requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAA10Y",timeout=60).text
t=pd.read_csv(io.StringIO(r));t.index=pd.to_datetime(t.iloc[:,0]);baa=pd.to_numeric(t.iloc[:,1],errors="coerce").dropna()
b60=(baa-baa.shift(60))  # 社債の上乗せ金利の60営業日変化（ポイント）
EP=['1997-10-27','1998-08-31','2000-04-14','2000-10-12','2001-04-02','2001-09-18','2002-08-05','2002-12-09','2008-10-07','2020-03-12','2025-04-04']
def at(s,d):
    i=s.index.get_indexer([pd.Timestamp(d)],method="ffill")[0];return s.iloc[i]
def fwd(s,d,k):
    i=s.index.get_indexer([pd.Timestamp(d)],method="bfill")[0];return (s.iloc[i+k]/s.iloc[i]-1)*100 if i+k<len(s) else np.nan
print("== A：11局面の中身（予測の元にした例）")
for e in EP:
    sp200=(at(sp,e)/sp[:e].iloc[-200:].mean()-1)*100;p1y=(at(sp,e)/sp[:e].iloc[-252]-1)*100
    print(f"  {e} 社債上乗せ金利60日変化 {at(b60,e):+.2f}pt・S&P1年 {p1y:+.0f}%・200日線{sp200:+.0f}% → 日経20日{fwd(nk,e,20):+.1f}% 60日{fwd(nk,e,60):+.1f}% 120日{fwd(nk,e,120):+.1f}%")
yrs=[e[:4] for e in EP];print("  年の偏り:",{y:yrs.count(y) for y in sorted(set(yrs))},"→ 1997〜2002年が",sum(1 for y in yrs if y<='2002'),"/11")
now="2026-11-20";print(f"\n  今回 {now}：社債上乗せ金利60日変化 {at(b60,now):+.2f}pt（最新 {baa.index[-1].date()} {baa.iloc[-1]:.2f}%）")
print("\n== B：1局面ずつ外して作った予測の幅（p10〜p90）に、外した局面の最初の20日が入った割合")
P={e:(nk[pd.Timestamp(e):].iloc[:61].values/nk[pd.Timestamp(e):].iloc[0]-1)*100 for e in EP}
for e in EP:
    o=np.array([P[x][:61] for x in EP if x!=e]);lo,hi=np.percentile(o,10,axis=0),np.percentile(o,90,axis=0)
    a=P[e][:21];ins=np.mean((a>=lo[:21])&(a<=hi[:21]))*100;print(f"  {e}：{ins:.0f}%（上に外れ {np.mean(a>hi[:21])*100:.0f}%・下に外れ {np.mean(a<lo[:21])*100:.0f}%）")
cur=nk["2026-11-20":].iloc[:21];c=(cur.values/cur.iloc[0]-1)*100;o=np.array([P[x][:len(c)] for x in EP])
print(f"  今回：{np.mean((c>=np.percentile(o,10,axis=0))&(c<=np.percentile(o,90,axis=0)))*100:.0f}%")
print("\n== C：社債の状態で分ける（60日変化 +0.3pt未満＝落ち着き／以上＝悪化）")
for lab,f in (("落ち着き",lambda e:at(b60,e)<0.3),("悪化",lambda e:at(b60,e)>=0.3)):
    s=[e for e in EP if f(e)];print(f"  {lab} {len(s)}例 {s}：日経60日 中央値 {np.median([fwd(nk,e,60) for e in s]):+.1f}%・120日 {np.nanmedian([fwd(nk,e,120) for e in s]):+.1f}%")
print("\n== D：もっと広い比較：日経が1年高値から−12〜−25%の日（1990年〜）を社債の状態で分ける")
dd=(nk/nk.rolling(252).max()-1)*100;bb=b60.reindex(nk.index,method="ffill")
base=pd.DataFrame({"dd":dd,"b":bb,"f20":(nk.shift(-20)/nk-1)*100,"f60":(nk.shift(-60)/nk-1)*100}).dropna()
base=base[(base.dd<=-12)&(base.dd>=-25)&(base.index>="1990-01-01")]
for lab,m in (("落ち着き(<+0.3pt)",base.b<0.3),("悪化(≥+0.3pt)",base.b>=0.3)):
    x=base[m];print(f"  {lab} {len(x)}日：60日後 中央値{x.f60.median():+.1f}%・10%点{x.f60.quantile(.1):+.1f}%・90%点{x.f60.quantile(.9):+.1f}%・−10%以上下げた割合{(x.f60<=-10).mean()*100:.0f}%")
print("  5年ごと（落ち着き側の60日後の中央値）：",{f"{y}":round(base[(base.b<0.3)&(base.index.year//5*5==y)].f60.median(),1) for y in range(1990,2026,5) if len(base[(base.b<0.3)&(base.index.year//5*5==y)])})
print("  5年ごと（悪化側の60日後の中央値）：",{f"{y}":round(base[(base.b>=0.3)&(base.index.year//5*5==y)].f60.median(),1) for y in range(1990,2026,5) if len(base[(base.b>=0.3)&(base.index.year//5*5==y)])})
