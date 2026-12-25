# 検証126：①スライドの3シナリオ（S&P 2027/3末）を、今と同じ状態の過去で確かめる ②NISA 360万円を1月に一括か、毎月30万円に分けるか（円建て）
import yfinance as yf,pandas as pd,numpy as np,json
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
sp=g("^GSPC")
for k,v in json.load(open("data/idx_daily.json"))["S&P500"].items(): sp.loc[pd.Timestamp(k)]=float(v)
sp=sp.sort_index();sp=sp[~sp.index.duplicated(keep="last")]
last=sp.iloc[-1];hi=sp.iloc[-252:].max();print(f"S&P {sp.index[-1].date()} {last:,.2f}・1年の高値 {hi:,.0f}（{sp.iloc[-252:].idxmax().date()}）・高値から {(last/hi-1)*100:.1f}%")
H=len(pd.bdate_range("2026-12-17","2027-03-31"))-3   # 米国の休場を除いたおよその営業日数
v=sp.values;dd=((sp/sp.rolling(252).max()-1)*100).values;up=(sp>sp.rolling(750).mean()).values
idx=np.where((np.abs(dd-dd[-1])<=6)&(up==up[-1]))[0];idx=idx[idx+H<len(v)-1]
end=np.array([v[i+H]/v[i] for i in idx])*last;mn=np.array([v[i+1:i+H+1].min()/v[i] for i in idx])*last;mx=np.array([v[i+1:i+H+1].max()/v[i] for i in idx])*last
print(f"\n①今と同じ状態の日 {len(idx)}日 → {H}営業日後（3月末）")
print(f" 3月末が 6,750〜7,200（基本・55%）：{((end>=6750)&(end<=7200)).mean()*100:.0f}%")
print(f" 途中で 6,300以下（弱気・30%）：{(mn<=6300).mean()*100:.0f}%／3月末が 6,000〜6,300：{((end>=6000)&(end<=6300)).mean()*100:.0f}%")
print(f" 途中で 7,300以上（強気・15%）：{(mx>=7300).mean()*100:.0f}%／3月末が7,300以上：{(end>=7300).mean()*100:.0f}%")
print(f" 3月末 中央 {np.median(end):,.0f}・90% {np.percentile(end,5):,.0f}〜{np.percentile(end,95):,.0f}")
# ② 円建て：S&P×ドル円（オルカンの約6割が米国）と、ACWI×ドル円（2009年〜）
jpy=g("JPY=X")
for nm,t in (("S&P500（円建て）","^GSPC"),("全世界株ACWI（円建て）","ACWI")):
    p=g(t);x=(p*jpy.reindex(p.index,method="ffill")).dropna()
    rows=[]
    for y in range(x.index[0].year+1,2026):
        s=x[x.index.year==y]
        if len(s)<200: continue
        m=s.groupby(s.index.month).head(1)  # 各月の最初の日
        lump=s.iloc[-1]/s.iloc[0];units=(1/m).sum()/12;dca=s.iloc[-1]*units
        path_l=s/s.iloc[0];worst_l=(path_l.min()-1)*100
        # 分割の途中の最大含み損（投入済み額に対して）
        inv=0;u=0;w=0
        for d0,pr in s.items():
            if d0 in m.index: inv+=1;u+=1/pr
            w=min(w,(u*pr/inv-1)*100)
        pre=x[:s.index[0]].iloc[-252:];ddy=(s.iloc[0]/pre.max()-1)*100
        rows.append((y,(lump-1)*100,(dca-1)*100,worst_l,w,ddy))
    R=pd.DataFrame(rows,columns=["y","lump","dca","wl","wd","dd"])
    print(f"\n②{nm}：{R.y.min()}〜{R.y.max()}年の{len(R)}回（1月一括 vs 毎月12回、その年の年末で比較）")
    print(f" 一括が勝った年 {int((R.lump>R.dca).sum())}/{len(R)}・平均 一括 {R.lump.mean():+.1f}%／分割 {R.dca.mean():+.1f}%")
    print(f" 年の途中の最大含み損（中央値）：一括 {R.wl.median():.1f}%／分割 {R.wd.median():.1f}%・最悪 一括 {R.wl.min():.1f}%／分割 {R.wd.min():.1f}%")
    for b in range(1995,2030,5):
        q=R[(R.y>=b)&(R.y<b+5)]
        if len(q): print(f"  {b}〜：一括の勝ち {int((q.lump>q.dca).sum())}/{len(q)}・差の平均 {(q.lump-q.dca).mean():+.1f}pt")
    w=R[R.dd<=-10];print(f" 年初に円建てで高値から−10%以下だった年 {len(w)}回：一括の勝ち {int((w.lump>w.dca).sum())}/{len(w)}・差の平均 {(w.lump-w.dca).mean():+.1f}pt  {', '.join(f'{int(a)}({b:+.0f}/{c:+.0f})' for a,b,c in zip(w.y,w.lump,w.dca))}")
    print(f" 今の位置（円建て）：高値から {(x.iloc[-1]/x.iloc[-252:].max()-1)*100:.1f}%")
