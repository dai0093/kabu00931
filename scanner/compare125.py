# 検証125：日経の10営業日後の「向き」を当てられる情報はあるか（毎年、前年までのデータだけで学習→その年を予測）
import yfinance as yf,pandas as pd,numpy as np,json,warnings;warnings.filterwarnings("ignore")
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
def g(t):
    d=yf.download(t,period="max",progress=False,auto_adjust=True)["Close"].squeeze().dropna();d.index=pd.to_datetime(d.index).tz_localize(None);return d
nk=g("^N225")
for k,v in json.load(open("data/nk_daily.json")).items(): nk.loc[pd.Timestamp(k)]=float(v)
nk=nk.sort_index();nk=nk[~nk.index.duplicated(keep="last")][:"2026-12-15"]
sp,vix,hyg,ief,kre=g("^GSPC"),g("^VIX"),g("HYG"),g("IEF"),g("KRE")
H=10
def us(x):  # 東京の引け時点で知っている米国の値＝前日以前の米国終値
    return x.reindex(nk.index-pd.Timedelta(days=1),method="ffill").values
X=pd.DataFrame(index=nk.index)
X["dd"]=(nk/nk.rolling(252).max()-1)*100;X["r1"]=nk.pct_change()*100;X["r5"]=nk.pct_change(5)*100;X["r20"]=nk.pct_change(20)*100
X["ma200"]=(nk/nk.rolling(200).mean()-1)*100;X["ma3y"]=(nk/nk.rolling(750).mean()-1)*100
spdd=(sp/sp.rolling(252).max()-1)*100;X["spdd"]=us(spdd);X["spr5"]=us(sp.pct_change(5)*100);X["vix"]=us(vix);X["vix5"]=us(vix.diff(5))
X["dec"]=((X.index.month==12)&(X.index.day>=15)).astype(int)
X["hy20"]=us((hyg/ief).pct_change(20)*100);X["kre"]=us((kre/kre.rolling(252,min_periods=60).max()-1)*100)
y=(nk.shift(-H)/nk-1)*100;X["y"]=y
base=["dd","r1","r5","r20","ma200","ma3y","spdd","spr5","vix","vix5","dec"];cred=base+["hy20","kre"]
def wf(cols,start,label):
    D=X[cols+["y"]].dropna();P=[]
    for yr in range(start,2026):
        tr=D[D.index<pd.Timestamp(f"{yr}-01-01")-pd.Timedelta(days=20)];te=D[D.index.year==yr]
        if len(tr)<1000 or len(te)==0: continue
        sc=StandardScaler().fit(tr[cols]);m=LogisticRegression(C=0.1,max_iter=500).fit(sc.transform(tr[cols]),(tr.y>0).astype(int))
        p=m.predict_proba(sc.transform(te[cols]))[:,1];P.append(pd.DataFrame({"p":p,"y":te.y.values,"base":(tr.y>0).mean()},index=te.index))
    R=pd.concat(P);R["hit"]=((R.p>0.5)==(R.y>0))
    print(f"\n■{label}（{R.index[0].year}〜、{len(R)}日）")
    print(f" 当たり率 {R.hit.mean()*100:.1f}%／いつも『上』と言った場合 {(R.y>0).mean()*100:.1f}%")
    for lo,hi,nm in ((0.6,1.01,"自信あり『上』p≥0.6"),(0,0.4,"自信あり『下』p≤0.4"),(0.4,0.6,"どちらとも言えない")):
        q=R[(R.p>=lo)&(R.p<hi)]
        if len(q): print(f" {nm}：{len(q)}日（{len(q)/len(R)*100:.0f}%）→ 実際に上 {(q.y>0).mean()*100:.0f}%・10日後の平均 {q.y.mean():+.2f}%")
    R["blk"]=(R.index.year//5)*5
    print(" 5年ごと（当たり率／いつも上／『上』予測の日の平均−『下』予測の日の平均）：")
    for b,q in R.groupby("blk"):
        sp_=q[q.p>0.5].y.mean()-q[q.p<=0.5].y.mean() if (q.p<=0.5).any() and (q.p>0.5).any() else np.nan
        print(f"  {b}〜{b+4}：{q.hit.mean()*100:.0f}%／{(q.y>0).mean()*100:.0f}%／差 {sp_:+.2f}pt")
    return R
R1=wf(base,1996,"モデルA：日経・米国株・VIX・季節")
R2=wf(cred,2010,"モデルB：Aに社債・地銀株を追加")
# 単純な規則（学習なし）
print("\n■単純な規則（学習なし、1991年〜）")
D=X.dropna(subset=["y","dd","r5","vix"]);D=D[D.index>="1991-01-01"]
for nm,m in (("ふだん",D.dd<999),("直近5日−3%以下（戻り）",D.r5<=-3),("高値から−15〜−25%",(D.dd<=-15)&(D.dd>=-25)),("VIX25以上",D.vix>=25),("米国株が高値から−10%以下",D.spdd<=-10),("12月後半",D.dec==1)):
    q=D[m];print(f" {nm}：{len(q)}日 上 {(q.y>0).mean()*100:.0f}%・平均 {q.y.mean():+.2f}%")
# 今（12/15引け時点）の予測
for cols,lab in ((base,"A"),(cred,"B")):
    D=X[cols+["y"]].dropna();sc=StandardScaler().fit(D[cols]);m=LogisticRegression(C=0.1,max_iter=500).fit(sc.transform(D[cols]),(D.y>0).astype(int))
    xn=X[cols].iloc[[-1]];p=m.predict_proba(sc.transform(xn))[0,1]
    print(f"\n今（{X.index[-1].date()}引け）モデル{lab}：10営業日後に上がる確率 {p*100:.0f}%")
    print("  入力:",{k:round(float(v),2) for k,v in xn.iloc[0].items()})
    print("  効き方（標準化した係数）:",{k:round(float(c),2) for k,c in zip(cols,m.coef_[0])})
