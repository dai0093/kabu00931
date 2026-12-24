# 検証118：下げ相場の年のサンタラリー後、いつから・どこまで下げたか（S&P500と日経）
import yfinance as yf,pandas as pd
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
for nm,t in (("S&P500","^GSPC"),("日経平均","^N225")):
    s=g(t);print(f"\n■{nm}")
    for y in (2000,2001,2002,2007,2008):
        a=s[(s.index.year==y)&(s.index.month==12)];b=s[s.index.year==y+1]
        bd=s[s.index<a.index[-5]].index[-1];ed=b.index[1];base,end=s[bd],s[ed]
        prev_lo=s[:bd].iloc[-120:];pl_d=prev_lo.idxmin()
        f=s[ed:].iloc[:250];pk_d=f.iloc[:40].idxmax();lo_d=f[pk_d:].idxmin()
        brk=f[f<prev_lo.min()];bk=brk.index[0].date() if len(brk) else "割らず"
        print(f" {y}年末：基準 {bd.date()} {base:,.0f} → ラリー終わり {ed.date()} {end:,.0f}（{(end/base-1)*100:+.1f}%）")
        print(f"   その後の天井 {pk_d.date()} {f[pk_d]:,.0f}（ラリー終わりから{(f[pk_d]/end-1)*100:+.1f}%）→ 1年内の底 {lo_d.date()} {f[lo_d]:,.0f}（天井から{(f[lo_d]/f[pk_d]-1)*100:+.1f}%・ラリー前の基準から{(f[lo_d]/base-1)*100:+.1f}%）")
        print(f"   直前120日の安値 {pl_d.date()} {prev_lo.min():,.0f} を割った日：{bk}")
