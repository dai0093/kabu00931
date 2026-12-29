# 検証203：寄りのあとの向き（寄り→引け）は何で分かるか
# A 寄りの時点で分かること（日足2005年〜）：寄りの上げ幅、米国から見た上げすぎ（寄りの上げ幅−β×前夜SOX）、前日の東京
# B 場中に分かること（1時間足2年）：最初の1時間、KOSPIの最初の1時間、ナスダック100先物（東京9〜10時）→ 10時〜引け
import yfinance as yf,pandas as pd,numpy as np,warnings;warnings.filterwarnings("ignore")
T={"日経平均":"^N225","東エレク":"8035.T","アドバンテスト":"6857.T","イビデン":"4062.T","SBG":"9984.T","フジクラ":"5803.T","レーザーテック":"6920.T","ディスコ":"6146.T"}
sox=yf.download("^SOX",period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();sox.index=pd.to_datetime(sox.index).tz_localize(None)
sr=np.log(sox).diff()
print("■A 寄りの時点で分かること → 寄り→引け（日足、2005年〜）")
ALL=[]
for nm,t in T.items():
    d=yf.download(t,period="max",progress=False,auto_adjust=False)[["Open","Close"]].dropna();d.columns=["O","C"];d.index=pd.to_datetime(d.index).tz_localize(None)
    d=d[(d.index>="2005-01-01")&(d.O>0)]
    d["gap"]=np.log(d.O/d.C.shift());d["oc"]=np.log(d.C/d.O);d["prev"]=np.log(d.C.shift()/d.C.shift(2))
    d["sox"]=sr.reindex(d.index-pd.Timedelta(days=1),method="ffill").values
    d=d.dropna();d=d[d.gap.abs()<0.2]
    # βは過去250日の寄りの上げ幅÷前夜SOX（その日より前だけで）
    b=(d.gap.rolling(250).cov(d.sox)/d.sox.rolling(250).var()).shift(1);d["over"]=d.gap-b*d.sox;d=d.dropna();d["nm"]=nm;ALL.append(d)
    c1=d.oc.corr(d.gap);c2=d.oc.corr(d.over);c3=d.oc.corr(d.prev)
    up=d[d.over>=0.015];dn=d[d.over<=-0.015]
    print(f" {nm}：{len(d)}日 相関（寄り→引け と）寄りの上げ幅 {c1:+.2f}・上げすぎ {c2:+.2f}・前日 {c3:+.2f}／上げすぎ+1.5%以上 {len(up)}日→引けが寄りより下 {(up.oc<0).mean()*100:.0f}%（平均 {up.oc.mean()*100:+.2f}%）／下げすぎ−1.5%以下 {len(dn)}日→寄りより上 {(dn.oc>0).mean()*100:.0f}%")
A=pd.concat(ALL);A["blk"]=(A.index.year//5)*5
print(" 全銘柄まとめ・5年ごと（上げすぎ+1.5%以上の日に、引けが寄りより下だった割合／ふだん）：")
for b0,q in A.groupby("blk"):
    u=q[q.over>=0.015];print(f"  {b0}〜：{(u.oc<0).mean()*100:.0f}%（{len(u)}日）／ふだん {(q.oc<0).mean()*100:.0f}%")
print("\n■B 場中に分かること（1時間足、直近2年）→ 10時〜引けの向き。合図は10時までに確定する値だけ（先取りなし）")
def h1(t):
    x=yf.download(t,period="730d",interval="60m",progress=False,auto_adjust=True)[["Open","Close"]].dropna();x.columns=["O","C"];x.index=x.index.tz_convert("Asia/Tokyo");return x
nq=h1("NQ=F");ks=h1("^KS11")
for nm in ["日経平均","東エレク","アドバンテスト","イビデン","SBG","フジクラ"]:
    x=h1(T[nm]);R=[]
    for day,g in x.groupby(x.index.date):
        g=g[g.index.hour>=9]
        b9=g[g.index.hour==9]
        if len(b9)!=1 or len(g)<4: continue
        p10=float(b9.C.iloc[0]);first=np.log(p10/float(b9.O.iloc[0]));rest=np.log(float(g.C.iloc[-1])/p10)
        n=nq[(nq.index.date==day)&(nq.index.hour>=8)&(nq.index.hour<=9)]   # 8:00〜10:00に確定
        k=ks[(ks.index.date==day)&(ks.index.hour==9)]                         # 9:00〜10:00に確定
        R.append(dict(first=first,rest=rest,nq=np.log(n.C.iloc[-1]/n.O.iloc[0]) if len(n) else np.nan,ks=np.log(k.C.iloc[0]/k.O.iloc[0]) if len(k) else np.nan,d=day))
    R=pd.DataFrame(R)
    def hit(col):
        q=R.dropna(subset=[col]);q=q[q[col].abs()>0.002]
        if len(q)<30: return "—"
        h=(np.sign(q[col])==np.sign(q.rest));half=len(q)//2
        return f"{h.mean()*100:.0f}%（{len(q)}日、前半の年 {h.iloc[:half].mean()*100:.0f}%・後半 {h.iloc[half:].mean()*100:.0f}%）"
    print(f" {nm}：最初の1時間と同じ向き {hit('first')}／ナスダック先物8〜10時と同じ {hit('nq')}／KOSPI 9〜10時と同じ {hit('ks')}")
    t=R[R.d==pd.Timestamp("2026-12-24").date()]
    if len(t): print(f"   今日：最初の1時間 {t['first'].iloc[0]*100:+.2f}%・ナスダック先物 {t.nq.iloc[0]*100:+.2f}%・KOSPI {t.ks.iloc[0]*100:+.2f}%")
