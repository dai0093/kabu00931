"""2026年の資産クラス別騰落（2025年最終営業日の終値 → 最新の終値）。円建て＝ドル建て×ドル円。配当込み（調整後終値）"""
import yfinance as yf, pandas as pd
A=[("米国株","VTI","$"),("日本株（TOPIX）","1306.T","¥"),("日本株（日経平均）","^N225","¥"),("金","GLD","$"),("米国債7-10年","IEF","$"),("日本国債","2510.T","¥"),("米国REIT","VNQ","$"),("日本REIT","1343.T","¥"),("先進国株（日米除く）","VEA","$"),("アジア株（日本除く）","AAXJ","$"),("新興国株","VWO","$")]
X=yf.download([a[1] for a in A]+["JPY=X"],start="2025-12-15",auto_adjust=True,progress=False)["Close"].ffill()
b=X[X.index<"2026-01-01"].iloc[-1];l=X.iloc[-1];fx=l["JPY=X"]/b["JPY=X"]
print("基準",X[X.index<"2026-01-01"].index[-1].date(),"最新",X.index[-1].date(),f"ドル円 {b['JPY=X']:.2f}→{l['JPY=X']:.2f}")
R=[]
for n,s,c in A:
    r=l[s]/b[s];R.append((n,s,(r-1)*100,(r*(fx if c=='$' else 1)-1)*100,b[s],l[s]))
for n,s,u,y,p0,p1 in sorted(R,key=lambda x:-x[3]): print(f"{n}|{s}|{p0:.2f}|{p1:.2f}|現地{u:+.1f}%|円{y:+.1f}%")
