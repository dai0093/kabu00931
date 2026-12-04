# 検証102：AI関連の決算（米国）の翌営業日、日本のAI関連株はふだんより大きく動いたか
import yfinance as yf,pandas as pd,numpy as np
JP={"アドバンテスト":"6857.T","東京エレクトロン":"8035.T","日経平均":"^N225"}
J={k:yf.download(v,period="10y",progress=False,auto_adjust=True)["Close"].squeeze().dropna() for k,v in JP.items()}
for k in J: J[k].index=pd.to_datetime(J[k].index).tz_localize(None)
for t in ["NVDA","AVGO","MU","ORCL","MSFT","AMD","TSM"]:
    try: E=yf.Ticker(t).get_earnings_dates(limit=40).index
    except Exception as e: print(t,e);continue
    E=[pd.Timestamp(d).tz_convert("America/New_York").tz_localize(None) for d in E if pd.Timestamp(d)<pd.Timestamp.now(tz="UTC")]
    line=f"== {t} 決算{len(E)}回："
    for nm,s in J.items():
        r=s.pct_change()*100;a=r.abs();moves=[]
        for d in E:
            nx=s.index[s.index>d.normalize()+pd.Timedelta(hours=23)]  # 米国の発表の翌日の東京
            if len(nx): moves.append(r.loc[nx[0]])
        m=np.array([x for x in moves if x==x])
        if len(m): line+=f" {nm} 翌日の値動きの大きさ 平均{np.mean(np.abs(m)):.2f}%（ふだん{a.mean():.2f}%）・−3%以下 {int((m<=-3).sum())}/{len(m)}（ふだん{(r<=-3).mean()*100:.1f}%）"
    print(line)
