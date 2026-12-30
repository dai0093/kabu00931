# 検証201：12/24朝の予測の入力（SOX・SMH 12/23）が正しかったか。日足と30分足を並べる
import yfinance as yf,pandas as pd
for t in ["^SOX","SMH","^GSPC"]:
    d=yf.download(t,period="10d",progress=False,auto_adjust=True)["Close"].squeeze().dropna()
    print(t,"日足:",[(str(i.date()),round(float(v),2)) for i,v in d.iloc[-4:].items()])
    h=yf.download(t,period="5d",interval="30m",progress=False,auto_adjust=True)["Close"].squeeze().dropna();h.index=h.index.tz_convert("America/New_York")
    for dd in sorted(set(h.index.date))[-3:]:
        w=h[h.index.date==dd];print("   30分足",dd,"始",round(float(w.iloc[0]),2),"最後",w.index[-1].strftime("%H:%M"),round(float(w.iloc[-1]),2))
import json;N=json.load(open("data/nextday.json"));print("記録の更新",N.get("updatedAt"))
