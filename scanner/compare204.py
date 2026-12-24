# 検証204：寄りで高く始まった日（前日比+2%以上）に、その日のうちに寄り値をどれだけ割るか（日足2005年〜）
import yfinance as yf,pandas as pd,numpy as np
T={"東エレク":"8035.T","アドバンテスト":"6857.T","イビデン":"4062.T","SBG":"9984.T","フジクラ":"5803.T","レーザーテック":"6920.T","ディスコ":"6146.T"}
ALL=[]
for nm,t in T.items():
    d=yf.download(t,period="max",progress=False,auto_adjust=False)[["Open","High","Low","Close"]].dropna();d.columns=["O","H","L","C"];d.index=pd.to_datetime(d.index).tz_localize(None)
    d=d[(d.index>="2005-01-01")&(d.O>0)];d["gap"]=d.O/d.C.shift()-1;d["dn"]=d.L/d.O-1;d["oc"]=d.C/d.O-1;d["nm"]=nm;ALL.append(d.dropna())
A=pd.concat(ALL);A["blk"]=(A.index.year//5)*5
for lab,m in (("寄りが前日比+2%以上",A.gap>=0.02),("ふだん（寄りが±1%以内）",A.gap.abs()<0.01)):
    q=A[m];print(f"■{lab}：{len(q)}日")
    for x in (0.01,0.02,0.03):
        print(f"  その日のうちに寄り値から−{int(x*100)}%以上下げた：{(q.dn<=-x).mean()*100:.0f}%")
    print(f"  寄り値から最も下げた幅の中央値 {q.dn.median()*100:.1f}%・引けが寄りより下 {(q.oc<0).mean()*100:.0f}%")
q=A[A.gap>=0.02]
print(" 5年ごと（寄り+2%以上の日に、寄り値から−2%以上下げた割合）：")
for b0,g in q.groupby("blk"): print(f"  {b0}〜：{(g.dn<=-0.02).mean()*100:.0f}%（{len(g)}日）")
# 買い方の比較：寄り+2%以上の日に ①寄りで買う ②寄り値−2%に指値、届かなければ引けで買う → 10営業日後の引けまで
print("\n■買い方の比較（寄り+2%以上の日、10営業日後の引けまでの損益）")
R=[]
for nm,t in T.items():
    d=[x for x in ALL if x.nm.iloc[0]==nm][0].copy();d["C10"]=d.C.shift(-10)
    g=d[(d.gap>=0.02)].dropna(subset=["C10"])
    for i,r in g.iterrows():
        a=r.C10/r.O-1;lim=r.O*0.98;filled=r.L<=lim;b=r.C10/(lim if filled else r.C)-1
        R.append((i,a,b,filled))
R=pd.DataFrame(R,columns=["d","a","b","f"]);R["blk"]=(R.d.dt.year//5)*5
print(f" 全体 {len(R)}回：①寄りで買う 平均 {R.a.mean()*100:+.2f}%／②指値（届かなければ引け） 平均 {R.b.mean()*100:+.2f}%・指値が約定 {R.f.mean()*100:.0f}%・②が①より良い {(R.b>R.a).mean()*100:.0f}%")
for b0,g in R.groupby("blk"): print(f"  {b0}〜：① {g.a.mean()*100:+.2f}%／② {g.b.mean()*100:+.2f}%（差 {(g.b-g.a).mean()*100:+.2f}pt）")
