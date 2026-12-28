# 検証117：サンタクロースラリー（年末最後の5営業日＋年明け2営業日）の過去の傾向
import yfinance as yf,pandas as pd,numpy as np
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
for nm,t,y0 in (("S&P500","^GSPC",1950),("日経平均","^N225",1965)):
    s=g(t);rows=[]
    for y in range(y0,2026):
        a=s[(s.index.year==y)&(s.index.month==12)];b=s[s.index.year==y+1]
        if len(a)<10 or len(b)<30: continue
        base=s[s.index<a.index[-5]].iloc[-1];end=b.iloc[1]
        r=(end/base-1)*100
        hi=s[s.index<=a.index[-6]].iloc[-252:].max();dd=(base/hi-1)*100   # ラリー開始前の位置（1年高値から）
        m1=(s[s.index<=a.index[-6]].iloc[-1]/s[s.index<=a.index[-6]].iloc[-21]-1)*100  # 直前20日
        jan=(b[b.index.month==1].iloc[-1]/a.iloc[-1]-1)*100
        yr=(b.iloc[-1]/a.iloc[-1]-1)*100 if y+1<2026 else np.nan
        mn=(b.iloc[:250].min()/a.iloc[-1]-1)*100 if y+1<2026 else np.nan
        rows.append(dict(y=y,r=r,dd=dd,m1=m1,jan=jan,yr=yr,mn=mn))
    R=pd.DataFrame(rows)
    print(f"\n■{nm}（{R.y.min()}〜{R.y.max()}年末、{len(R)}回）")
    print(f" 上がった {int((R.r>0).sum())}/{len(R)}（{(R.r>0).mean()*100:.0f}%）・平均 {R.r.mean():+.2f}%・中央値 {R.r.median():+.2f}%")
    # ふだんの7営業日
    s7=(s/s.shift(7)-1)*100;s7=s7[s7.index.year>=y0]
    print(f" ふだんの7営業日：上がる {(s7>0).mean()*100:.0f}%・平均 {s7.mean():+.2f}%")
    print(" 5年ごと：")
    for b0 in range(y0-y0%5,2026,5):
        q=R[(R.y>=b0)&(R.y<b0+5)]
        if len(q): print(f"  {b0}〜{b0+4}：上昇 {int((q.r>0).sum())}/{len(q)}・平均 {q.r.mean():+.1f}%")
    w=R[R.dd<=-10];o=R[R.dd>-10]
    print(f" 12月後半に高値から−10%以下だった年：{len(w)}回 → 上昇 {int((w.r>0).sum())}/{len(w)}・平均 {w.r.mean():+.2f}%  {', '.join(f'{int(a)}({b:+.1f}%)' for a,b in zip(w.y,w.r))}")
    print(f" それ以外：{len(o)}回 → 上昇 {int((o.r>0).sum())}/{len(o)}・平均 {o.r.mean():+.2f}%")
    w2=R[R.m1<=-3];print(f" 直前20日が−3%以下：{len(w2)}回 → 上昇 {int((w2.r>0).sum())}/{len(w2)}・平均 {w2.r.mean():+.2f}%  {', '.join(f'{int(a)}({b:+.1f}%)' for a,b in zip(w2.y,w2.r))}")
    f=R.dropna(subset=["yr"]);up=f[f.r>0];dn=f[f.r<=0]
    print(f" 言い伝え『来なければ翌年は悪い』：来た年 翌年下落 {int((up.yr<0).sum())}/{len(up)}・翌年平均 {up.yr.mean():+.1f}%・1年内最安中央値 {up.mn.median():+.1f}%")
    print(f"                              来なかった年 翌年下落 {int((dn.yr<0).sum())}/{len(dn)}・翌年平均 {dn.yr.mean():+.1f}%・1年内最安中央値 {dn.mn.median():+.1f}%  {', '.join(f'{int(a)}({b:+.0f}%)' for a,b in zip(dn.y,dn.yr))}")
    # 5年ごとの言い伝え
    for b0 in range(y0-y0%5,2026,5):
        q=f[(f.y>=b0)&(f.y<b0+5)];d=q[q.r<=0]
        if len(d): print(f"  {b0}〜：来なかった{len(d)}回のうち翌年下落 {int((d.yr<0).sum())}")
    print(" 今年の位置：12/15時点 高値から", round((s.iloc[-1]/s.iloc[-252:].max()-1)*100,1),"%・直前20日",round((s.iloc[-1]/s.iloc[-21]-1)*100,1),"%")
