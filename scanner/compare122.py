# 検証122：出口の幅を一律（トレーリング4%・損切り最大−8%）にするか、銘柄の揺れ（ATR）に合わせるか
import yfinance as yf,pandas as pd,numpy as np
T=["6857.T","8035.T","6920.T","6146.T","4062.T","7735.T","6723.T","3436.T","285A.T","6981.T","6963.T","4063.T","6762.T","5803.T","6702.T","9984.T","4004.T","6871.T","7729.T","7203.T","8306.T","6758.T","9432.T","4502.T","8058.T"]
D=yf.download(T,period="max",progress=False,auto_adjust=False,group_by="ticker")
def frames():
    for t in T:
        try: d=D[t][["Open","High","Low","Close"]].dropna()
        except Exception: continue
        d=d[d.index>="2005-01-01"]
        if len(d)<300: continue
        tr=pd.concat([d.High-d.Low,(d.High-d.Close.shift()).abs(),(d.Low-d.Close.shift()).abs()],axis=1).max(axis=1)
        d["atrp"]=tr.rolling(14).mean()/d.Close
        yield t,d
# ① トレーリング：20日高値を更新した日に有効化したとして、高値×(1−幅)を終値で割ったら翌日寄りで売る。60日で打ち切り
def trail_test(d,mode):
    out=[];C,O,H,A=d.Close.values,d.Open.values,d.High.values,d.atrp.values;hi20=d.Close.rolling(20).max().values;i=60
    while i<len(d)-61:
        if C[i]>=hi20[i] and not np.isnan(A[i]):
            w={"fix4":0.04,"atr1.5":1.5*A[i],"atr2":2*A[i],"atr3":3*A[i]}[mode];pk=C[i];j=i+1
            while j<min(i+60,len(d)-1):
                pk=max(pk,H[j])
                if C[j]<=pk*(1-w): break
                j+=1
            ex=O[j+1] if j+1<len(d) else C[j];out.append((d.index[i],(ex/C[i]-1)*100,j-i,A[i]));i=j+1
        else: i+=1
    return out
# ② 損切り：毎月初に買ったとして、損切り＝取得−ATR×2（上限なし）／上限−8%／一律−8%。60日後か損切りで終了
def stop_test(d,mode):
    out=[];C,O,L,A=d.Close.values,d.Open.values,d.Low.values,d.atrp.values
    for i in range(60,len(d)-61,21):
        if np.isnan(A[i]): continue
        w={"atr2":2*A[i],"atr2cap8":min(2*A[i],0.08),"fix8":0.08}[mode];st=C[i]*(1-w);ex=C[i+60]
        for j in range(i+1,i+61):
            if L[j]<=st: ex=min(O[j],st);break
        out.append((d.index[i],(ex/C[i]-1)*100,A[i]))
    return out
F=list(frames())
print("■トレーリング（20日高値で有効化→高値から幅を割ったら売り）")
for m in ["fix4","atr1.5","atr2","atr3"]:
    R=pd.DataFrame([x for t,d in F for x in trail_test(d,m)],columns=["d","r","days","a"])
    hv=R[R.a>=0.04];lv=R[R.a<0.025]
    blk=" ".join(f"{b}:{R[(R.d.dt.year//5)*5==b].r.mean():+.2f}" for b in range(2005,2030,5))
    print(f" {m}：{len(R)}回 平均 {R.r.mean():+.2f}%・保有{R.days.median():.0f}日 ／値動き大(ATR≥4%) {hv.r.mean():+.2f}%（{len(hv)}回）／小(ATR<2.5%) {lv.r.mean():+.2f}%   5年ごと {blk}")
print("\n■損切り（毎月初に買い、60営業日か損切りまで）")
for m in ["atr2","atr2cap8","fix8"]:
    R=pd.DataFrame([x for t,d in F for x in stop_test(d,m)],columns=["d","r","a"]);hv=R[R.a>=0.04]
    blk=" ".join(f"{b}:{R[(R.d.dt.year//5)*5==b].r.mean():+.2f}" for b in range(2005,2030,5))
    print(f" {m}：{len(R)}回 平均 {R.r.mean():+.2f}%・最悪5% {R.r.quantile(.05):+.1f}% ／値動き大 平均 {hv.r.mean():+.2f}%・最悪5% {hv.r.quantile(.05):+.1f}%（{len(hv)}回）  5年ごと {blk}")
print("\n今のATR（14日）:",", ".join(f"{t[:-2]} {d.atrp.iloc[-1]*100:.1f}%" for t,d in F if t in("285A.T","4062.T","6857.T","8035.T","9984.T","5803.T")))
