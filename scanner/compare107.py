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
print(f"  今日：高値 前日比{H.iloc[-1]:+.1f}%・直前5日{P5.iloc[-1]:+.1f}%・引け{C.iloc[-1]:+.1f}%")
# B
B7={"6857.T":"アドバンテスト","285A.T":"キオクシア","4062.T":"イビデン","5803.T":"フジクラ","8035.T":"東京エレクトロン","9984.T":"ソフトバンクG","200A.T":"半導体ETF"}
X={};Y={}
for t,n in B7.items():
    d=yf.download(t,period="60d",interval="5m",progress=False,auto_adjust=False);d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];d=d.dropna()
    d.index=d.index.tz_convert("Asia/Tokyo");X[n]=d
    dd=yf.download(t,period="90d",progress=False,auto_adjust=False);dd.columns=[c[0] if isinstance(c,tuple) else c for c in dd.columns];dd.index=pd.to_datetime(dd.index).tz_localize(None);Y[n]=dd.Close
days=sorted(set(X["アドバンテスト"].index.date))
print("\n== B：朝に急騰した日（7銘柄平均の高値が前日比+4%以上）に、『5銘柄以上が自分の高値から−3%以上離れた』時刻")
res=[]
for dy in days:
    cl={};hi={};prev={}
    for n,d in X.items():
        g=d[d.index.date==dy]
        if not len(g): continue
        p=Y[n][Y[n].index.date<dy]
        if not len(p): continue
        prev[n]=float(p.iloc[-1]);cl[n]=g.Close;hi[n]=g.High.cummax()
    if len(cl)<5: continue
    CL=pd.DataFrame(cl).ffill();HI=pd.DataFrame(hi).ffill();PV=pd.Series(prev)
    up=((HI/PV-1)*100).mean(axis=1)  # 平均の『その時点までの高値』の前日比
    off=((CL/HI-1)*100<=-3).sum(axis=1)
    bk=(CL/PV).mean(axis=1)
    if up.max()<4: continue
    sig=off[(off>=5)&(up>=4)];t=sig.index.min() if len(sig) else None
    tot=(bk[bk.idxmax():].min()/bk.max()-1)*100
    rem=(bk[t:].min()/bk[t]-1)*100 if t is not None else np.nan
    res.append((dy,up.max(),tot,t,rem))
    print(f"  {dy} 朝の高値 平均+{up.max():.1f}% 高値→安値{tot:.1f}% | 合図 {t.strftime('%H:%M') if t is not None else 'なし'}"+(f"（合図の後さらに{rem:.1f}%）" if t is not None else ""))
r=[x for x in res if x[3] is not None];big=[x for x in res if x[2]<=-5]
print(f"  急騰した日 {len(res)}日：合図あり {len(r)}日。合図の後さらに−3%以上下げた {sum(1 for x in r if x[4]<=-3)}/{len(r)}。急騰の後に−5%以上崩れた日 {len(big)}日のうち合図あり {sum(1 for x in big if x[3] is not None)}")
