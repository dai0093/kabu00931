"""出口エンジン（売りの指示と通知）。自動売買はしない。発注は富士さんがSBI証券で行う。

保有の登録：Secret「HOLDINGS」に {"コード": ["銘柄名", 株数, 取得単価, 目標価格(省略可)]} 。
  取得単価が無い銘柄は対象外（以前からの保有は売り指示を出さない方針のまま）。

ルール（2026/12/4 イビデン6679円の取り逃しから）
  利確の指値   ＝ 目標 × 0.995（キリ番・抵抗帯のヒゲで届かないのを防ぐ）。目標省略時は 取得単価 ＋ ATR×3
  損切りの逆指値 ＝ 取得単価 − ATR×2（ATR＝日足14日の平均の値幅）。ただし最大−8%
  トレーリング  ＝ 指値に一度届いたら有効。高値 × 0.96
  ブレイク失敗  ＝ 有効化した後に指値×0.98を割り込んだら売り（同じ足のヒゲで即売りしない）
SBIは国内株のトレーリング注文が無いため、
  ・引け後（EOD）：逆指値を引き上げる値を通知 → SBIの逆指値を訂正するだけ
  ・場中（INTRADAY=1）：到達・売り・損切り接近を通知。条件が続く間は再通知（1日4回まで）
状態は data/exits.enc に暗号化して保存（保有を公開リポジトリに平文で置かない）。

検証：python scanner/exits.py --replay 4062 6679  → data/exits_replay.md
"""
import sys as _s,os as _o;_s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)));import ntfy_once
import base64, json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

import pandas as pd
import yfinance as yf

sys.path.insert(0, os.path.dirname(__file__))
JST = timezone(timedelta(hours=9))
ENC = "data/exits.enc"
TRAIL = 0.04          # 高値からの下落幅
LIMIT_K = 0.995       # 目標の0.5%下に指値
ATR_STOP = _SA
ATR_TGT = 3.0
MAX_RESEND = 4
FAIL_K = 0.98         # ブレイク失敗＝指値の2%下を割る（同じ足のヒゲだけで売らない。検証11/11で6,609円売り→高値6,985円を逃したため）
from core import MAX_STOP, STOP_ATR as _SA
STOP_CAP = 1 - MAX_STOP  # 損切りは最大−8%（買いの通知 core.plan と同じ1つの規則）
CLICK = "https://dai0093.github.io/kabu00931/signals.html#exits"


def tick(p):
    """東証の呼値（TOPIX100以外の一般銘柄）に合わせて丸める"""
    for lim, t in ((3000, 1), (5000, 5), (30000, 10), (50000, 50), (300000, 100), (500000, 500)):
        if p <= lim:
            return t
    return 1000


def rd(p, up=False):
    t = tick(p)
    q = p / t
    return int((int(q) + (1 if up and q != int(q) else 0)) * t)


def atr14(d):
    h, l, c = d["High"], d["Low"], d["Close"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return float(tr.tail(14).mean())


def col(df, t):
    return df.xs(t, axis=1, level=1) if isinstance(df.columns, pd.MultiIndex) else df


def levels(cost, target, atr):
    tgt = target or cost + ATR_TGT * atr
    return {"limit": rd(tgt * LIMIT_K), "stop0": rd(max(cost - ATR_STOP * atr, cost * STOP_CAP), up=True), "target": round(tgt)}


def step(st, lv, price, hi):
    """1回分の判定。st（状態）を更新し、出す通知の (キー, 件名, 本文, 優先度) を返す"""
    out = []
    st["peak"] = max(st.get("peak", 0), hi)
    if not st.get("armed") and st["peak"] >= lv["limit"]:
        st["armed"] = True
        out.append(("hit", "指値に到達", f"利確の指値 {lv['limit']:,}円に届きました。SBIで売れていなければ今売る（ここからはトレーリングで追います）", 5))
    trail = rd(st["peak"] * (1 - TRAIL), up=True) if st.get("armed") else None
    st["trail"] = trail
    if st.get("armed"):
        fail = rd(lv["limit"] * FAIL_K, up=True)
        line = max(trail, fail)
        if price <= line:
            why = f"ブレイク失敗（指値{lv['limit']:,}円の2%下 {fail:,}円を割り込み）" if trail < fail else f"高値{st['peak']:,.0f}円から−4%"
            out.append(("sell", "売り", f"{why}。現在 {price:,.0f}円 ≦ 売り線 {line:,}円。成行で売る", 5))
    if price <= lv["stop0"]:
        out.append(("stop", "損切り", f"現在 {price:,.0f}円 ≦ 損切り {lv['stop0']:,}円。逆指値が約定していなければ成行で売る", 5))
    elif price <= lv["stop0"] * 1.01:
        out.append(("near", "損切り接近", f"現在 {price:,.0f}円。損切り {lv['stop0']:,}円まで1%以内", 4))
    return out


def sbi_stop(st, lv):
    """SBIに置いておく逆指値＝損切りとトレーリング線の高い方"""
    return max(lv["stop0"], st.get("trail") or 0)


# ---------- 暗号化した状態の読み書き ----------
def _key(salt):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=310_000).derive(os.environ["DASH_PASS"].encode())


def load_state():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        raw = base64.b64decode(open(ENC).read().strip())
        return json.loads(AESGCM(_key(raw[:16])).decrypt(raw[16:28], raw[28:], None))
    except Exception as e:
        print("状態なし/読めない", e)
        return {"codes": {}}


def save_state(obj):
    from private import encrypt
    encrypt(obj, ENC)


def ntfy(title, body, pr):
    T = os.environ.get("NTFY_TOPIC")
    if not T:
        print("[通知]", title, body)
        return
    q = urllib.parse.urlencode({"title": title, "priority": str(pr), "tags": "money_with_wings", "click": CLICK})
    ntfy_once.urlopen(urllib.request.Request(f"https://ntfy.sh/{T}?{q}", data=body.encode("utf-8"), method="POST"), timeout=30)


def held():
    from private import raw_holdings, sync_inbox
    try: sync_inbox()
    except Exception as ex: print("受け取り失敗", ex)
    out = {}
    try:
        for k, v in raw_holdings().items():
            if len(v) >= 3 and v[2]:
                out[str(k)] = {"name": v[0], "shares": float(v[1]), "cost": float(v[2]), "target": float(v[3]) if len(v) >= 4 and v[3] else None}
    except Exception as e:
        print("HOLDINGSの形式が不正", e)
    return out


def run():
    H = held()
    if not H or not os.environ.get("DASH_PASS"):
        print("取得単価つきの保有が無い、またはDASH_PASS未設定")
        return
    intraday = os.environ.get("INTRADAY") == "1"
    now = datetime.now(JST)
    today = now.date().isoformat()
    S = load_state()
    codes = S.setdefault("codes", {})
    tk = [c + ".T" for c in H]
    d = yf.download(tk, period="3mo", interval="1d", auto_adjust=False, progress=False, group_by="ticker")
    m = yf.download(tk, period="1d", interval="5m", auto_adjust=False, progress=False, group_by="ticker") if intraday else None
    for c, h in H.items():
        t = c + ".T"
        try:
            dd = (d[t] if isinstance(d.columns, pd.MultiIndex) else d).dropna()
            atr = atr14(dd)
            lv = levels(h["cost"], h["target"], atr)
            st = codes.get(c, {})
            if st.get("cost") != h["cost"]:      # 新規・買い直しは状態を作り直す
                st = {"cost": h["cost"], "since": today, "peak": 0}
            if intraday:
                mm = (m[t] if isinstance(m.columns, pd.MultiIndex) else m).dropna()
                price, hi = float(mm["Close"].iloc[-1]), float(mm["High"].max())
            else:
                price, hi = float(dd["Close"].iloc[-1]), float(dd["High"].iloc[-1])
            if st.get("day") != today:
                st["day"], st["sent"] = today, {}
            alerts = step(st, lv, price, hi)
            for key, ttl, body, pr in alerts:
                n = st["sent"].get(key, 0)
                if n < MAX_RESEND:
                    ntfy(f"【{ttl}】{h['name']}({c})" + (f" 再通知{n}回目" if n else ""), body + "\n（対応したらHOLDINGSから外すか、Toolの「売った」で記録）", pr)
                    st["sent"][key] = n + 1
            st["active"] = [a[0] for a in alerts]
            stop = sbi_stop(st, lv)
            if not intraday:
                prev = st.get("told_stop")
                if prev is None:
                    ntfy(f"【出口の設定】{h['name']}({c})",
                         f"SBIに2本だけ入れてください（期間は最長で）\n半分：OCO 指値 {lv['limit']:,}円／逆指値 {stop:,}円\n残り半分：逆指値 {stop:,}円のみ（以後は引け後の通知どおり引き上げ）\n"
                         f"計算：指値＝目標{lv['target']:,}×0.995／逆指値＝max(取得{h['cost']:,.0f}−ATR{atr:,.0f}×2, 取得×0.92)", 4)
                    st["told_stop"] = stop
                elif stop > prev:
                    ntfy(f"【逆指値の引き上げ】{h['name']}({c})",
                         f"SBIの逆指値を {prev:,}円 → {stop:,}円 に訂正\n計算：高値{st['peak']:,.0f}×0.96＝{st['peak']*0.96:,.0f}→呼値で{stop:,}円", 4)
                    st["told_stop"] = stop
            st.update({"name": h["name"], "price": price, "atr": round(atr), "sbi_stop": stop, **lv, "at": now.isoformat(timespec="minutes")})
            codes[c] = st
        except Exception as e:
            print("失敗", c, e)
    for c in [c for c in codes if c not in H]:
        codes.pop(c)                              # 売却済み（HOLDINGSから外した）
    S["at"] = now.isoformat(timespec="minutes")
    save_state(S)
    print(json.dumps({c: {k: v for k, v in s.items() if k in ("price", "limit", "stop0", "trail", "sbi_stop", "active")} for c, s in codes.items()}, ensure_ascii=False))


# ---------- 検証：過去の15分足で、通知がいつ出て幾らで売れたかを再現 ----------
def replay(code, target, days=20):
    t = code + ".T"
    d = col(yf.download(t, period="6mo", interval="1d", auto_adjust=False, progress=False), t).dropna()
    q = col(yf.download(t, period=f"{days}d", interval="15m", auto_adjust=False, progress=False), t).dropna()
    q.index = q.index.tz_convert(JST)
    start = q.index[0].date()
    cost = round(target / 1.08)                  # 取得単価は仮置き（目標が+8%になる値）
    dd0 = d[d.index.date < start]
    lv = levels(cost, target, atr14(dd0))
    L = [f"# 出口エンジン 再現検証 {code}（{datetime.now(JST):%Y-%m-%d %H:%M}）", "",
         f"- 期間：{start} 〜 {q.index[-1].date()}（15分足）",
         f"- 目標 {target:,}円 → 利確の指値 = {target:,} × 0.995 = {lv['limit']:,}円",
         f"- 取得単価（仮）= {target:,} ÷ 1.08 = {cost:,}円、ATR14 = {atr14(dd0):,.0f}円",
         f"- 損切り = max({cost:,} − {atr14(dd0):,.0f} × 2, {cost:,} × 0.92) = {lv['stop0']:,}円",
         "- 場中通知は「データ遅れ20分＋実行間隔20分」を見込み、条件成立の2本後（30分後）の15分足の終値で売れたとして計算", ""]
    st, lag, fired = {"peak": 0}, 2, []
    for i in range(len(q)):
        r = q.iloc[i]
        for key, ttl, body, _ in step(st, lv, float(r["Close"]), float(r["High"])):
            if key in ("hit", "sell", "stop") and not any(f[0] == key for f in fired):
                j = min(i + lag, len(q) - 1)
                fired.append((key, q.index[i], float(r["Close"]), q.index[j], float(q.iloc[j]["Close"])))
                L.append(f"- {q.index[i]:%m/%d %H:%M} 【{ttl}】{body}")
                L.append(f"  - 30分遅れで売った場合：{q.index[j]:%m/%d %H:%M} 終値 {float(q.iloc[j]['Close']):,.0f}円")
    # SBIに置いた注文だけ（場中の通知を見なかった場合）。半分＝OCO（指値＋逆指値）、残り半分＝逆指値のみ（引け後に引き上げ）
    L += ["", "## SBIに置いた注文だけで売れたか（場中の通知を見なかった場合）", "- 半分A：OCO（指値＋逆指値）／半分B：逆指値のみ、引け後に通知どおり引き上げ"]
    st2, stopB, A, B = {"peak": 0}, lv["stop0"], None, None
    for day, g in q.groupby(q.index.date):
        for ts, r in g.iterrows():
            if A is None and r["High"] >= lv["limit"]:
                A = (ts, lv["limit"], "指値")
            elif A is None and r["Low"] <= lv["stop0"]:
                A = (ts, min(float(r["Open"]), lv["stop0"]), "逆指値")
            if B is None and r["Low"] <= stopB:
                B = (ts, min(float(r["Open"]), stopB), "逆指値")
        if B:
            break
        step(st2, lv, float(g["Close"].iloc[-1]), float(g["High"].max()))
        new = sbi_stop(st2, lv)
        if new != stopB:
            L.append(f"- {day} 引け：高値 {st2['peak']:,.0f} × 0.96 = {st2['peak']*0.96:,.0f} → 逆指値 {stopB:,} → {new:,}円")
        stopB = new
    for nm, x in (("A", A), ("B", B)):
        L.append(f"- 半分{nm}：{x[0]:%m/%d %H:%M} {x[2]}で約定 {x[1]:,.0f}円" if x else f"- 半分{nm}：期間中は未約定（逆指値 {stopB:,}円で待機中）")
    if A and B:
        L.append(f"- 平均：({A[1]:,.0f} + {B[1]:,.0f}) ÷ 2 = {(A[1]+B[1])/2:,.0f}円")
    last = float(q["Close"].iloc[-1])
    L += ["", f"## 比較：何もしなかった場合　現在 {last:,.0f}円"]
    for key, t0, p0, t1, p1 in fired:
        L.append(f"- {key}：通知時 {p0:,.0f}円 → 30分遅れ {p1:,.0f}円（現在より {p1 - last:+,.0f}円）")
    open("data/exits_replay.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--replay":
        replay(sys.argv[2], float(sys.argv[3]))
    else:
        run()
