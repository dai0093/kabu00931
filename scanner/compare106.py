# 検証106：今日（12/4）と同じ規模のAI・半導体株の1日の急落は過去にあったか。その後どうなったか
import yfinance as yf,pandas as pd,numpy as np
T={"6857.T":"アドバンテスト","8035.T":"東京エレクトロン","9984.T":"ソフトバンクG","6146.T":"ディスコ","6920.T":"レーザーテック"}
D={}
for t,n in T.items():
    d=yf.download(t,start="2000-01-01",progress=False,auto_adjust=False);d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];D[n]=d.dropna()
nk=yf.download("^N225",start="2000-01-01",progress=False,auto_adjust=True)["Close"].squeeze().dropna()
sox=yf.download("^SOX",start="2000-01-01",progress=False,auto_adjust=True)["Close"].squeeze().dropna()
idx=sorted(set().union(*[set(d.index) for d in D.values()]))
hl=pd.DataFrame({n:(d.Low/d.High-1)*100 for n,d in D.items()}).reindex(idx)
cc=pd.DataFrame({n:d.Close.pct_change()*100 for n,d in D.items()}).reindex(idx)
ok=hl.notna().sum(axis=1)>=3
m_hl=hl.mean(axis=1);m_cc=cc.mean(axis=1)
today=m_hl.index[-1]
print(f"今日 {today.date()}：高値→安値の平均 {m_hl.iloc[-1]:.1f}%・前日比の平均 {m_cc.iloc[-1]:.1f}%（{int(hl.iloc[-1].notna().sum())}銘柄）")
sel=m_hl[(ok)&(m_hl<=-9)&(m_cc<=-5)].index
print(f"\n同じ規模（高値→安値の平均−9%以下・前日比の平均−5%以下）：{len(sel)}日")
for d in sel:
    i=nk.index.get_indexer([d],method="bfill")[0]
    f=lambda k:(nk.iloc[i+k]/nk.iloc[i]-1)*100 if i+k<len(nk) else np.nan
    sp=sox[sox.index<d];sx=(sp.iloc[-1]/sp.iloc[-2]-1)*100 if len(sp)>2 else np.nan
    print(f"  {d.date()} 高値→安値{m_hl[d]:.1f}% 前日比{m_cc[d]:.1f}% 前夜SOX{sx:+.1f}% | 日経 5日後{f(5):+.1f}% 20日後{f(20):+.1f}% 60日後{f(60):+.1f}%")
