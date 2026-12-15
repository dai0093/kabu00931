# 検証110：作り直す予測方法の検証。『今と同じ下げの深さ』の日を広く集め、長期の流れ（3年線の上か下か）で分ける。
import yfinance as yf,pandas as pd,numpy as np
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
H=[5,10,20,40,60,120]
def build(s):
    dd=(s/s.rolling(252).max()-1)*100;ma=s.rolling(750).mean();up=s>ma
    F={h:(s.shift(-h)/s-1)*100 for h in H}
    return pd.DataFrame({"dd":dd,"up":up,**{f"f{h}":F[h] for h in H}})
for t,nm in (("^N225","日経平均"),("^SOX","SOX")):
    s=g(t);B=build(s);now=B.iloc[-1];print(f"\n==== {nm}：今 高値から{now.dd:.1f}%・3年線の{'上' if now.up else '下'}")
    sel=B[(B.dd<=now.dd+6)&(B.dd>=now.dd-6)].dropna(subset=["f60"])
    for lab,m in (("3年線の上",sel.up),("3年線の下",~sel.up)):
        x=sel[m];print(f"  {lab} {len(x)}日：60日後 中央値{x.f60.median():+.1f}%・10〜90% {x.f60.quantile(.1):+.1f}〜{x.f60.quantile(.9):+.1f}%・120日後 中央値{x.f120.median():+.1f}%")
        print("    5年ごと60日後の中央値:",{y:round(x[x.index.year//5*5==y].f60.median(),1) for y in range(1975,2026,5) if (x.index.year//5*5==y).sum()>20})
    # 5年区間を1つずつ外して作った幅（今と同じ流れの側だけ）に、外した区間の実績が入った割合
    side=sel[sel.up==now.up];cov=[]
    for y in range(1975,2026,5):
        te=side[side.index.year//5*5==y];tr=side[side.index.year//5*5!=y]
        if len(te)<20: continue
        for h in (20,60):
            lo,hi=tr[f"f{h}"].quantile(.1),tr[f"f{h}"].quantile(.9);c=((te[f"f{h}"]>=lo)&(te[f"f{h}"]<=hi)).mean()*100
            cov.append((y,h,round(c)))
    print("  区間を外した検証（80%の幅に入った割合、目標80%）：",cov)
    # 11/20に新しい方法で出していたら
    if nm=="日経平均":
        a=s.index.get_indexer([pd.Timestamp("2026-11-20")])[0];B0=build(s.iloc[:a+1]);n0=B0.iloc[-1]
        side0=B0[(B0.dd<=n0.dd+6)&(B0.dd>=n0.dd-6)&(B0.up==n0.up)]
        P=[];ok=0;tot=0
        for k in range(1,len(s)-a):
            fk=(s.shift(-k)/s-1)*100;v=fk.reindex(side0.index).dropna()
            lo,hi=np.percentile(v,10),np.percentile(v,90);act=(s.iloc[a+k]/s.iloc[a]-1)*100;tot+=1;ok+=lo<=act<=hi
            P.append(f"{s.index[a+k].strftime('%m/%d')}:{act:+.1f}({lo:+.1f}〜{hi:+.1f})")
        print(f"  11/20にこの方法で出していたら：80%の幅に入った日 {ok}/{tot}");print("   ",", ".join(P))
