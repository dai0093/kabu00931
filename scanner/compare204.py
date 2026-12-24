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
