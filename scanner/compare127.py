# 検証127：当てられる向きはあるか。①前夜の米国→翌日の日経の向き ②大きく下げた後の反発→その後の数日のS&P
import yfinance as yf,pandas as pd,numpy as np,json,warnings;warnings.filterwarnings("ignore")
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
nk=g("^N225")
for k,v in json.load(open("data/nk_daily.json")).items(): nk.loc[pd.Timestamp(k)]=float(v)
nk=nk.sort_index();nk=nk[~nk.index.duplicated(keep="last")]
sp,sox,nq,jpy,vix=g("^GSPC"),g("^SOX"),g("^IXIC"),g("JPY=X"),g("^VIX")
for k,v in json.load(open("data/idx_daily.json"))["S&P500"].items(): sp.loc[pd.Timestamp(k)]=float(v)
sp=sp.sort_index();sp=sp[~sp.index.duplicated(keep="last")]
def prev_us(x):  # 東京の日付tに、t より前の最後の米国終値の前日比
    r=x.pct_change()*100;return r.reindex(nk.index-pd.Timedelta(days=1),method="ffill").values
D=pd.DataFrame({"y":nk.pct_change().values*100,"sox":prev_us(sox),"sp":prev_us(sp),"nq":prev_us(nq),"jpy":prev_us(jpy)},index=nk.index).dropna()
D=D[D.index>="1995-01-01"]
print("■①前夜の米国 → 翌日の日経（前日比の向き）")
P=[]
for yr in range(2000,2027):
    tr=D[D.index.year<yr].iloc[-2500:];te=D[D.index.year==yr]
    if len(te)==0: continue
    X=np.c_[np.ones(len(tr)),tr.sox,tr.jpy];b=np.linalg.lstsq(X,tr.y,rcond=None)[0]
    pr=b[0]+b[1]*te.sox+b[2]*te.jpy;P.append(pd.DataFrame({"p":pr,"y":te.y}))
R=pd.concat(P);R["hit"]=np.sign(R.p)==np.sign(R.y)
print(f" 全体 {len(R)}日：向きの当たり {R.hit.mean()*100:.1f}%（いつも『上』なら {(R.y>0).mean()*100:.1f}%）")
for lo,nm in ((1.0,"予測が±1%以上"),(2.0,"±2%以上")):
    q=R[R.p.abs()>=lo];print(f" {nm}：{len(q)}日 当たり {q.hit.mean()*100:.0f}%")
for b0 in range(2000,2030,5):
    q=R[(R.index.year>=b0)&(R.index.year<b0+5)]
    if len(q): print(f"  {b0}〜：当たり {q.hit.mean()*100:.0f}%（いつも上 {(q.y>0).mean()*100:.0f}%）")
X=np.c_[np.ones(2500),D.sox.iloc[-2500:],D.jpy.iloc[-2500:]];b=np.linalg.lstsq(X,D.y.iloc[-2500:],rcond=None)[0]
print(f" 式（直近10年）：日経% ＝ {b[0]:+.3f} ＋ {b[1]:.3f}×前夜SOX% ＋ {b[2]:.3f}×ドル円%")
s1=(sox.iloc[-1]/sox.iloc[-2]-1)*100;j1=(jpy.iloc[-1]/jpy.iloc[-2]-1)*100
print(f" 前夜：SOX {sox.index[-1].date()} {s1:+.2f}%・ドル円 {j1:+.2f}% → 日経の予測 {b[0]+b[1]*s1+b[2]*j1:+.2f}%（基準 {nk.index[-1].date()} {nk.iloc[-1]:,.0f}）")
# ②S&P：5日以上続落の後、高値から−8%以下で、2日で+3%以上反発した日 → その後1・3・5・10日
r=sp.pct_change()*100;dd=(sp/sp.rolling(252).max()-1)*100;streak=(r<0).astype(int)
st=streak.groupby((streak!=streak.shift()).cumsum()).cumsum()*streak
two=(sp/sp.shift(2)-1)*100;prior=st.shift(2)
m=(two>=3)&(dd.shift(2)<=-8)&(prior>=4)
ix=[i for i in np.where(m.values)[0]];ev=[];last=-99
for i in ix:
    if i-last>10: ev.append(i)
    last=i
print(f"\n■②S&P：4日以上続落→高値から−8%以下→2日で+3%以上の反発（{len(ev)}回、1950年〜）")
for h in (1,3,5,10,20):
    f=np.array([(sp.iloc[i+h]/sp.iloc[i]-1)*100 for i in ev if i+h<len(sp)])
    print(f" {h}日後：上 {(f>0).mean()*100:.0f}%・中央 {np.median(f):+.2f}%（ふだんの{h}日 上 {((sp.shift(-h)/sp-1)>0).mean()*100:.0f}%）")
print(" 例:",", ".join(f"{sp.index[i].date()}({(sp.iloc[min(i+5,len(sp)-1)]/sp.iloc[i]-1)*100:+.1f}%)" for i in ev[-12:]))
for b0 in range(1950,2030,15):
    f=[(sp.iloc[i+5]/sp.iloc[i]-1)*100 for i in ev if i+5<len(sp) and b0<=sp.index[i].year<b0+15]
    if f: print(f"  {b0}〜：5日後 上 {np.mean(np.array(f)>0)*100:.0f}%（{len(f)}回）")
print(f" 今日が該当するか：{bool(m.iloc[-1])}（{sp.index[-1].date()} 2日 {two.iloc[-1]:+.1f}%・2日前の高値から {dd.iloc[-3]:.1f}%・続落 {int(prior.iloc[-1])}日）")
