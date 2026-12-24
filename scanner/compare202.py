# 検証202：yf_fix で日足の欠け（12/22）が補われるか。1銘柄・複数銘柄・auto_adjust の違いで確かめる
import sys;sys.path.insert(0,"scanner")
import yfinance as yf;raw=yf.download
import yf_fix
for args,kw in ((("^SOX",),{"period":"1mo","progress":False,"auto_adjust":True}),(("SMH",),{"period":"1mo","progress":False,"auto_adjust":False}),
                ((["HYG","IEF","KRE","^GSPC"],),{"period":"1mo","progress":False,"auto_adjust":True}),((["^N225","8035.T"],),{"period":"1mo","progress":False,"auto_adjust":True})):
    a=raw(*args,**kw)["Close"];b=yf.download(*args,**kw)["Close"]
    print("■",args[0],"補う前:",[str(i.date()) for i in a.dropna(how="all").index[-4:]],"→ 補った後:",[str(i.date()) for i in b.dropna(how="all").index[-4:]])
    s=b.squeeze() if getattr(b,"ndim",1)==2 and b.shape[1]==1 else b
    try: print("   12/23の前日比:",((s.loc["2026-12-23"]/s.loc["2026-12-22"]-1)*100).round(2).to_dict() if hasattr(s.loc["2026-12-23"],"to_dict") else round(float(s.loc["2026-12-23"]/s.loc["2026-12-22"]-1)*100,2))
    except Exception as e: print("   12/22が無い",e)
