# 検証105：検知の遅れを埋める2つの合図。A=寄り付き直後（9:00〜9:15の平均の下げ） B=ゆっくり下げ（7銘柄の平均がその日の高値から−X%）
import yfinance as yf,pandas as pd,numpy as np
B={"6857.T":"アドバンテスト","285A.T":"キオクシア","4062.T":"イビデン","5803.T":"フジクラ","8035.T":"東京エレクトロン","9984.T":"ソフトバンクG","200A.T":"半導体ETF"}
C={}
for t in B:
    d=yf.download(t,period="60d",interval="5m",progress=False,auto_adjust=False);d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns]
    s=d.Close.dropna();s.index=s.index.tz_convert("Asia/Tokyo");C[B[t]]=s
    dd=yf.download(t,period="90d",progress=False,auto_adjust=False);dd.columns=[c[0] if isinstance(c,tuple) else c for c in dd.columns];C[B[t]+"_prev"]=dd.Close
P=pd.DataFrame({k:v for k,v in C.items() if not k.endswith("_prev")}).ffill();P=P[P.index.time<=pd.Timestamp("15:30").time()]
days=sorted(set(P.index.date))
def prevclose(n,d):
    s=C[n+"_prev"];s.index=pd.to_datetime(s.index).tz_localize(None);s=s[s.index.date<d];return float(s.iloc[-1]) if len(s) else np.nan
rows=[]
for d in days:
    g=P[P.index.date==d]
    if len(g)<20: continue
    pc=pd.Series({n:prevclose(n,d) for n in P.columns});rel=(g/pc-1).mean(axis=1)*100  # 前日比の平均
    bk=g.div(g.iloc[0]).mean(axis=1);hi=bk.cummax();fromhi=(bk/hi-1)*100
    lo_after=((bk[bk.idxmax():].min())/bk.max()-1)*100
    # A：9:15時点で前日比の平均が−2%以下（寄りから崩れ）
    a=rel[rel.index.time<=pd.Timestamp("09:15").time()];A=a.index[a<=-2.0].min() if (a<=-2.0).any() else None
    # B：高値から−2.5%（その日に高値を付けてから）
    b=fromhi.index[fromhi<=-2.5].min() if (fromhi<=-2.5).any() else None
    end=((bk.iloc[-1]/bk.max())-1)*100
    rows.append((d,bk.idxmax(),lo_after,A,b,bk,hi))
def lvl(bk,hi,t): return (bk[t]/hi[t]-1)*100
crash=[r for r in rows if r[2]<=-5];calm=[r for r in rows if r[2]>-5]
print(f"急落した日（平均が高値から−5%以上）{len(crash)}日")
for d,hit,lo,A,b,bk,hi in crash:
    rem=lambda t:(bk[t:].min()/bk[t]-1)*100
    print(f"  {d} 高値{hit.strftime('%H:%M')} 下げ{lo:.1f}% | A寄り崩れ {A.strftime('%H:%M')+f'（残り{rem(A):.1f}%）' if A is not None else '—'} | Bゆっくり {b.strftime('%H:%M')+f'（残り{rem(b):.1f}%）' if b is not None else '—'}")
fa=sum(1 for r in calm if r[3] is not None);fb=sum(1 for r in calm if r[4] is not None)
ca=sum(1 for r in crash if r[3] is not None);cb=sum(1 for r in crash if r[4] is not None)
print(f"\nA：急落日で出た {ca}/{len(crash)}、急落しなかった日で出た（空振り） {fa}/{len(calm)}")
print(f"B：急落日で出た {cb}/{len(crash)}、空振り {fb}/{len(calm)}")
for th in (2.0,3.0,3.5):
    n1=sum(1 for d,hit,lo,A,b,bk,hi in crash if ((bk/hi-1)*100<=-th).any());n2=sum(1 for d,hit,lo,A,b,bk,hi in calm if ((bk/hi-1)*100<=-th).any())
    print(f"  参考 B の基準を−{th}%にすると：急落日 {n1}/{len(crash)}、空振り {n2}/{len(calm)}")
