# 検証127：検証126の高い当たり率が「未来の情報の混入」でないかの点検
# 1) CME日経先物（NIY=F）の日足の時刻：最後の値が東京の寄り（9:00）より前か（1時間足で確認）
# 2) 先物の窓 niy_gap が当てているのは「夜間（前日終値→寄り）」だけで、「寄り→引け」は当てていないか
#    （もし日付が1日ずれて東京の当日の値動きを含んでいれば、寄り→引けも高く当たってしまう）
# 3) 1日古い先物（前々日の夜）に替えると当たりがどこまで落ちるか
import yfinance as yf,pandas as pd,numpy as np
def g(t,**k):
    d=yf.download(t,progress=False,auto_adjust=True,**k);d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];return d
h=g("NIY=F",period="5d",interval="60m")
print("■NIY=F 1時間足（最後の12本、東京時間）")
ix=h.index.tz_convert("Asia/Tokyo") if h.index.tz is not None else h.index
for t,c in zip(ix[-12:],h["Close"].iloc[-12:]): print(" ",t.strftime("%m/%d %H:%M"),f"{c:,.0f}")
dd=g("NIY=F",period="10d");print("■NIY=F 日足（最後の5本）");print(dd[["Open","Close"]].tail(5).round(0).to_string())
n=g("^N225",period="max");n.index=pd.to_datetime(n.index).tz_localize(None)
f=g("NIY=F",period="max");f.index=pd.to_datetime(f.index).tz_localize(None)
print("■^N225 日足（最後の5本）");print(n[["Open","Close"]].tail(5).round(0).to_string())
idx=n.index;s=f.index.values
def asof(lag):
    pos=np.searchsorted(s,idx.values,side="left")-lag;ok=pos>=0;v=f["Close"].values[np.where(ok,pos,0)];v=np.where(ok,v,np.nan);return pd.Series(v,index=idx)
pc=n["Close"].shift(1)
gap=n["Open"]/pc-1;cc=n["Close"]/pc-1;oc=n["Close"]/n["Open"]-1
for lag,nm in ((1,"前夜（本来の使い方）"),(2,"1日古い先物")):
    x=asof(lag)/pc-1
    print(f"\n■{nm}")
    for frm in ("2014-01-01","2026-10-01"):
        m=(x.index>=frm)&x.notna()
        for yn,y in (("寄り",gap),("終値",cc),("寄り→引け",oc)):
            a=pd.concat([x[m],y[m]],axis=1).dropna();a=a[a.iloc[:,1]!=0]
            hit=(np.sign(a.iloc[:,0])==np.sign(a.iloc[:,1])).mean();r=np.corrcoef(a.iloc[:,0],a.iloc[:,1])[0,1]
            print(f"  {frm[:7]}〜 {yn:5s}：向きの当たり {hit:.1%}（{len(a)}日）相関 {r:+.2f}")
# 4) 前日の後場（15:30）に分かる情報だけで終値の向き（夜間の米国を使わない）＝検証の比較用
own=(n["Close"].pct_change()).shift(1)
for frm in ("2014-01-01","2026-10-01"):
    a=pd.concat([own,cc],axis=1).dropna();a=a[a.index>=frm];a=a[a.iloc[:,1]!=0]
    print(f"\n■前日の値動きの向きをそのまま翌日に（{frm[:7]}〜）：当たり {(np.sign(a.iloc[:,0])==np.sign(a.iloc[:,1])).mean():.1%}")
