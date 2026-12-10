"""検証110：下値の線（openlines_core）は、狙いどおりの割合で安値を内側に収めるか。5年・7銘柄、毎日その日より前のデータだけで計算。
事前に決めた合格条件（2026-12-10、結果を見る前に固定。計算方法は1通りだけで、調整しない）：
 銘柄ごとに ①80%の線の内側が74〜86% ②50%の線の内側が44〜56% ③2%以上高く始まった日だけでも80%の線の内側が72〜88%（30日以上ある時）。
 3つとも満たした銘柄だけ画面に出す。参考として、幅を固定した場合（過去の下落率の80%点そのもの）との損失比較も出す。"""
import json, sys
import numpy as np, pandas as pd, yfinance as yf
sys.path.insert(0, "scanner")
from openlines_core import CODES, table, quant
T = {}
for c in CODES:
    d = yf.download(f"{c}.T", period="5y", progress=False, auto_adjust=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]; d.index = pd.to_datetime(d.index).tz_localize(None)
    d = d[d.index < "2026-12-10"]; T[c] = table(d); print(c, CODES[c], len(d), d.index[0].date(), d.index[-1].date())
R = []
raw = pd.concat([t["drop"] for t in T.values()])
for day in sorted(set().union(*[set(t.index) for t in T.values()])):
    q = quant(T, day)
    if not q: continue
    p = raw[raw.index < day]; p = p[p.index >= sorted(p.index.unique())[-250:][0]]; fx = p.quantile(.8)
    for c, t in T.items():
        if day in t.index and t.at[day, "base"] > 0:
            r = t.loc[day]; R.append((day, c, r["gap"], r["drop"], r["base"] * q[0], r["base"] * q[1], fx))
W = pd.DataFrame(R, columns=["d", "c", "gap", "y", "l50", "l80", "fx"])
pin = lambda y, f, q=.8: float(np.maximum(q * (y - f), (q - 1) * (y - f)).mean())
out = {}
for c in list(CODES) + ["全体"]:
    w = W if c == "全体" else W[W.c == c]; g = w[w.gap >= 2]
    a, b, e = (w.y <= w.l80).mean() * 100, (w.y <= w.l50).mean() * 100, (g.y <= g.l80).mean() * 100
    ok = 74 <= a <= 86 and 44 <= b <= 56 and (len(g) < 30 or 72 <= e <= 88)
    r6 = w[w.d >= w.d.max() - pd.Timedelta(days=182)]
    print(f"{CODES.get(c, c)}：{len(w)}日 80%線の内側{a:.1f}% 50%線の内側{b:.1f}% ／2%以上高く始まった{len(g)}日 {e:.1f}% ／直近半年{(r6.y <= r6.l80).mean()*100:.1f}% ／損失 今回{pin(w.y,w.l80):.3f} 固定幅{pin(w.y,w.fx):.3f} → {'合格' if ok else '不合格'}")
    if c != "全体": out[c] = {"ok": bool(ok), "n": len(w), "in80": round(a, 1), "in50": round(b, 1), "gap_n": len(g), "gap80": round(e, 1)}
json.dump(out, open("data/openlines_check.json", "w"), ensure_ascii=False, indent=1)
