"""防御方針C（finwatch.pyと同じ規則）を過去の価格から日次で再現する共通関数。
信号：日経1日≤−2%・−3%、日経5日≤−5%、SOX前夜≤−4%、銀行群1日≤−4%、金融機関基準（日・米の銀行：1日≤−5%/5日≤−10%、日本は60日高値比≤−25%も）
持つ割合：20営業日の最大点灯数 0本100%・1本50%・2本25%・3本以上0%。社債(HYG÷IEF)20日≤−2%の間は0%。前日までの値で判定。"""
import pandas as pd
def frac(nk, sox, jbk, ubk, hyg, ief, extra=None, hold=20):
    idx = nk.index
    sxp = sox.reindex(idx, method="ffill").shift(1)  # 東京から見た前夜
    j = jbk.reindex(idx, method="ffill"); u = ubk.reindex(idx, method="ffill")
    base = (j.pct_change() <= -0.05) | (j.pct_change(5) <= -0.10) | (j / j.rolling(60).max() - 1 <= -0.25) | \
           (u.pct_change() <= -0.05) | (u.pct_change(5) <= -0.10)
    S = pd.DataFrame({"n1": nk.pct_change() <= -0.02, "n3": nk.pct_change() <= -0.03, "n5": nk.pct_change(5) <= -0.05,
                      "sox": sxp.pct_change() <= -0.04, "bk": j.pct_change() <= -0.04, "base": base}).fillna(False)
    if extra is not None: S["extra"] = extra.reindex(idx, method="ffill").fillna(False)
    sh = S.sum(axis=1).rolling(hold, min_periods=1).max()
    f = sh.map(lambda n: 1.0 if n == 0 else 0.5 if n == 1 else 0.25 if n == 2 else 0.0)
    cr = (hyg / ief).reindex(idx, method="ffill").pct_change(20) * 100
    f[cr <= -2.0] = 0.0
    return f.shift(1).fillna(1.0), S
