# 検証121：1日で−10%以上下げた日を起点にすると、その後14営業日はどうなるか（日本の半導体・AI関連株）
import yfinance as yf,pandas as pd,numpy as np
T=["6857.T","8035.T","6920.T","6146.T","4062.T","7735.T","6723.T","3436.T","6526.T","285A.T","6981.T","6963.T","4063.T","6762.T","5803.T","6702.T","9984.T","4004.T","6871.T","7729.T"]
d=yf.download(T,period="max",progress=False,auto_adjust=True)["Close"];d.index=pd.to_datetime(d.index).tz_localize(None)
H=14;ev=[];base=[]
for t in T:
    s=d[t].dropna();s=s[s.index>="2000-01-01"]
    if len(s)<300: continue
    r=s.pct_change()*100;f=(s.shift(-H)/s-1)*100;mx=(s.rolling(H).max().shift(-H)/s-1)*100
    vol=r.rolling(60).std()
    for i in np.where((r<=-10).values)[0]:
        if i+H<len(s): ev.append((t,s.index[i],r.iloc[i],f.iloc[i],vol.iloc[i]))
    base+=list(f.dropna().values)
E=pd.DataFrame(ev,columns=["t","d","r","f","vol"]);base=np.array(base)
# 同じ日に複数銘柄→日単位にまとめた数も
print(f"1日−10%以下の日：{len(E)}件（{E.d.nunique()}日）")
print(f" その後14営業日：上昇 {(E.f>0).mean()*100:.0f}%・中央 {E.f.median():+.1f}%・平均 {E.f.mean():+.1f}%・25〜75% {E.f.quantile(.25):+.1f}〜{E.f.quantile(.75):+.1f}%")
print(f" ふだん：上昇 {(base>0).mean()*100:.0f}%・中央 {np.median(base):+.1f}%・25〜75% {np.percentile(base,25):+.1f}〜{np.percentile(base,75):+.1f}%")
E["blk"]=(E.d.dt.year//5)*5
for b,x in E.groupby("blk"): print(f"  {b}〜{b+4}：{len(x)}件 上昇 {(x.f>0).mean()*100:.0f}%・中央 {x.f.median():+.1f}%")
for lo,hi in ((-100,-15),(-15,-12),(-12,-10)):
    x=E[(E.r>lo)&(E.r<=hi)];print(f" 下げ {lo}〜{hi}%：{len(x)}件 上昇 {(x.f>0).mean()*100:.0f}%・中央 {x.f.median():+.1f}%")
print(" 2026年の例：",", ".join(f"{a}{b.date()}({c:+.0f}%→{e:+.0f}%)" for a,b,c,e,_ in E[E.d>="2026-01-01"].values[:30]))
