# 検証107：今日（12/4）の急落を、11時のニュースより前に傾向として捉えられたか
# A（日足・2000年〜）：連騰の後に朝AI株が急騰（高値が前日比+5%以上）した日は、引けにかけて崩れやすいか
# B（5分足・60日）：朝に急騰した後、7銘柄のうち多くが高値から−3%以上離れた（勢いが止まった）時点で、その後の急落を捉えられたか
import yfinance as yf,pandas as pd,numpy as np
T5={"6857.T":"アドバンテスト","8035.T":"東京エレクトロン","9984.T":"ソフトバンクG","6146.T":"ディスコ","6920.T":"レーザーテック"}
D={}
for t,n in T5.items():
    d=yf.download(t,start="2000-01-01",progress=False,auto_adjust=False);d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];D[n]=d.dropna()
idx=sorted(set().union(*[set(d.index) for d in D.values()]))
pc={n:d.Close.shift(1) for n,d in D.items()}
H=pd.DataFrame({n:(d.High/pc[n]-1)*100 for n,d in D.items()}).reindex(idx).mean(axis=1)
C=pd.DataFrame({n:(d.Close/pc[n]-1)*100 for n,d in D.items()}).reindex(idx).mean(axis=1)
HL=pd.DataFrame({n:(d.Low/d.High-1)*100 for n,d in D.items()}).reindex(idx).mean(axis=1)
P5=pd.DataFrame({n:(d.Close.shift(1)/d.Close.shift(6)-1)*100 for n,d in D.items()}).reindex(idx).mean(axis=1)
def rep(mask,lab):
    m=mask&H.notna()&C.notna();n=int(m.sum())
    if not n: print(lab,"0日");return
    rev=(C[m]<0).mean()*100;big=(HL[m]<=-8).mean()*100;give=(H[m]-C[m]).median()
    print(f"  {lab}：{n}日 → 引けで前日比マイナス {rev:.0f}%・高値→安値−8%以上 {big:.0f}%・高値から引けまでの戻し 中央値{give:.1f}ポイント")
print("== A：朝の急騰（5社平均の高値が前日比+5%以上）")
rep(H>=5,"すべて")
rep((H>=5)&(P5>=10),"直前5日で+10%以上上げていた")
rep((H>=5)&(P5<10),"直前5日の上げが+10%未満")
rep((H>=5)&(P5>=10)&(H.index>=pd.Timestamp("2023-01-01")),"同（2023年以降・AI相場）")
for th in (15,20):
    rep((H>=5)&(P5>=th),f"直前5日で+{th}%以上")
    rep((H>=5)&(P5>=th)&(H.index>=pd.Timestamp("2023-01-01")),f"直前5日で+{th}%以上（2023年以降）")
print("  該当日（直前5日+15%以上）:",", ".join(str(d.date()) for d in H[(H>=5)&(P5>=15)].index[-15:]))
print(f"  今日：高値 前日比{H.iloc[-1]:+.1f}%・直前5日{P5.iloc[-1]:+.1f}%・引け{C.iloc[-1]:+.1f}%")
