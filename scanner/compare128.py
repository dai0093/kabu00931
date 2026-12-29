# 検証128：先物の日足は何時の値か／先物を使わず「米国の終値だけ」で当てられるか
import yfinance as yf,pandas as pd,numpy as np
def g(t,**k):
    d=yf.download(t,progress=False,auto_adjust=True,**k);d.columns=[c[0] if isinstance(c,tuple) else c for c in d.columns];return d
# 1) 日足（日付d）の終値は、1時間足のどの時刻の値と一致するか（過去約2年）
h=g("NIY=F",period="730d",interval="60m");h.index=h.index.tz_convert("Asia/Tokyo")
dd=g("NIY=F",period="3y");dd.index=pd.to_datetime(dd.index).tz_localize(None)
dd=dd[dd.index>=h.index[0].tz_localize(None).normalize()]
bad=(dd["Open"]==dd["Close"]).mean();print(f"■日足のうち 始値＝終値 の壊れた行：{bad:.1%}（{len(dd)}日中）")
cnt={};n=0
for d,c in dd["Close"].items():
    if dd.loc[d,"Open"]==c: continue
    w=h[(h.index>=pd.Timestamp(d).tz_localize("Asia/Tokyo"))&(h.index<pd.Timestamp(d).tz_localize("Asia/Tokyo")+pd.Timedelta(hours=40))]
    if len(w)==0: continue
    j=(w["Close"]-c).abs().idxmin();rel=(j-pd.Timestamp(d).tz_localize("Asia/Tokyo")).total_seconds()/3600
    k="翌日 0〜9時" if 24<=rel<33 else ("当日 15時以降" if 15<=rel<24 else ("当日 8〜15時" if rel<15 else "翌日 9時以降"))
    cnt[k]=cnt.get(k,0)+1;n+=1
print("■日付dの日足の終値に一番近い1時間足の時刻（東京時間）");[print(f"  {k}：{v}日（{v/n:.0%}）") for k,v in sorted(cnt.items())]
# 2) 先物を使わず米国の終値（東京6時ごろ確定）だけで
n2=g("^N225",period="max");n2.index=pd.to_datetime(n2.index).tz_localize(None)
pc=n2["Close"].shift(1);Y={"寄り":n2["Open"]/pc-1,"終値":n2["Close"]/pc-1,"寄り→引け":n2["Close"]/n2["Open"]-1}
idx=n2.index
def asof(s):
    v=s.index.values;pos=np.searchsorted(v,idx.values,side="left")-1;ok=pos>=0
    return pd.Series(np.where(ok,s.values[np.where(ok,pos,0)],np.nan),index=idx)
for t in ("^GSPC","^NDX","^SOX","NVDA"):
    s=g(t,period="max")["Close"];s.index=pd.to_datetime(s.index).tz_localize(None);x=asof(s.pct_change())
    print(f"\n■前夜の{t}の向き → 日経")
    for frm in ("2014-01-01","2026-10-01"):
        for yn,y in Y.items():
            a=pd.concat([x,y],axis=1).dropna();a=a[a.index>=frm];a=a[a.iloc[:,1]!=0]
            print(f"  {frm[:7]}〜 {yn:5s}：当たり {(np.sign(a.iloc[:,0])==np.sign(a.iloc[:,1])).mean():.1%}（{len(a)}日）相関 {np.corrcoef(a.iloc[:,0],a.iloc[:,1])[0,1]:+.2f}")
