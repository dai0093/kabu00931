"""個別株の急落検知（取引時間中・引け後）：監視93銘柄で「日経で説明できない下げ」が自分のふだんの揺れの3倍以上（かつ前日比−3%以下）を検知し、ニュースの見出しを添えて通知。
2026-12-16 検証123：一律の前日比−7%は、通知の66%が市場全体の下げの日で、値動きの大きいAI株ばかり鳴っていた。銘柄ごとのβ（日経に対する同じ日の連動、250日）と、残りの揺れの標準偏差で判定する。
市場全体の急落は news_watch（一斉急落・1日の中の急落）が受け持つ。
先物・指数では分からない個別の悪材料（接収・不祥事・業績急変など）を拾うため。data/jumps.json"""
import sys as _s,os as _o;_s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)));import ntfy_once
import json, os, sys, urllib.parse, urllib.request, re, html
from datetime import datetime, timedelta, timezone
import pandas as pd, yfinance as yf
sys.path.insert(0, os.path.dirname(__file__))
from universe import STOCKS
STOCKS = {**STOCKS, "285A": "キオクシア", "4062": "イビデン", "5803": "フジクラ", "5801": "古河電工", "6525": "KOKUSAI", "6976": "太陽誘電", "8473": "SBI"}
JST = timezone(timedelta(hours=9)); TH = -3.0; ZTH = -3.0
_SP = "data/jumps_stats.json"
def _stats():
    """銘柄ごとのβ（日経に対する同じ日の連動）と、日経で説明できない揺れの標準偏差（250日）。1日1回だけ計算"""
    today = str(datetime.now(JST).date())
    try:
        S = json.load(open(_SP))
        if S.get("date") == today: return S["s"]
    except Exception: pass
    x = yf.download([c + ".T" for c in STOCKS] + ["^N225"], period="2y", auto_adjust=True, progress=False)["Close"].pct_change() * 100
    m = x["^N225"]; out = {}
    for c in STOCKS:
        try:
            df = pd.concat([x[c + ".T"], m], axis=1).dropna().iloc[-250:]; df.columns = ["x", "m"]
            b = float(df.x.cov(df.m) / df.m.var()); out[c] = [round(b, 3), round(float((df.x - b * df.m).std()), 3)]
        except Exception: pass
    json.dump({"date": today, "s": out}, open(_SP, "w")); return out
ST = _stats()
tk = [c + ".T" for c in STOCKS] + ["^N225"]
d = yf.download(tk, period="5d", interval="1d", auto_adjust=False, progress=False)["Close"]
m = yf.download(tk, period="1d", interval="5m", auto_adjust=False, progress=False)["Close"]
try:
    _n = d["^N225"].dropna(); _today = datetime.now(JST).date()
    _nl = float(m["^N225"].dropna().iloc[-1]) if m["^N225"].notna().any() else float(_n.iloc[-1])
    RNK = (_nl / float(_n[_n.index.date < _today].iloc[-1]) - 1) * 100
except Exception: RNK = 0.0
hits = []
for c, nm in STOCKS.items():
    t = c + ".T"
    try:
        s = d[t].dropna(); last = float(m[t].dropna().iloc[-1]) if t in m and m[t].notna().any() else float(s.iloc[-1])
        today = datetime.now(JST).date()
        prev = float(s[s.index.date < today].iloc[-1]) if (s.index.date < today).any() else float(s.iloc[-2])
        r = (last / prev - 1) * 100
        b, sd = ST.get(c, [1.0, None])
        if sd and r <= TH:
            z = (r - b * RNK) / sd
            if z <= ZTH: hits.append({"code": c, "name": nm, "r": round(r, 1), "price": round(last), "prev": round(prev), "z": round(z, 1),
                                      "note": f"{r:+.1f}%（日経{RNK:+.1f}%×β{b:.2f}で説明できない分 {r - b * RNK:+.1f}%＝ふだんの揺れ{sd:.1f}%の{abs(z):.1f}倍）"})
    except Exception:
        pass
    # 今日、他の銘柄は売買があるのにこの銘柄だけ売買が成立していない＝ストップ高・安の気配や売買停止の可能性
    try:
        today = datetime.now(JST).date(); ms = m[t].dropna() if t in m else pd.Series(dtype=float)
        others = m.dropna(how="all").index; trading = len(others) and pd.Timestamp(others[-1]).tz_convert(JST).date() == today
        if trading and (len(ms) == 0 or pd.Timestamp(ms.index[-1]).tz_convert(JST).date() < today):
            s = d[t].dropna(); prev = float(s[s.index.date < today].iloc[-1])
            hits.append({"code": c, "name": nm, "r": -99.0, "price": None, "prev": round(prev), "note": "本日まだ売買不成立（ストップ気配・売買停止の可能性）"})
    except Exception:
        pass
def news(q):
    try:
        u = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q, "hl": "ja", "gl": "JP", "ceid": "JP:ja"})
        x = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode("utf-8", "ignore")
        its = re.findall(r"<item>.*?<title>(.*?)</title>.*?<link>(.*?)</link>.*?<pubDate>(.*?)</pubDate>", x, re.S)[:20]
        from email.utils import parsedate_to_datetime
        out = []
        for a, b, c in its:
            try:
                if (datetime.now(JST) - parsedate_to_datetime(c)).total_seconds() > 172800: continue  # 48時間より古い記事は除く
            except Exception: continue
            out.append({"title": html.unescape(a), "url": b, "date": c})
        return out[:3]
    except Exception as e:
        return []
_u = {}
for h in hits: _u.setdefault(h["code"], h)  # 同じ銘柄の重複を除く
hits = list(_u.values())
for h in hits: h["news"] = [n for n in news(f"{h['name']} 株価") if re.search(r"急落|暴落|ストップ安|大幅安|下落|反落|続落|安値|売られ|下げ", n["title"]) and not re.search(r"株価・株式情報|株価はどうなる", n["title"])]
# 引け後・夜間：PTS（夜間取引）の急落・ストップ安と、海外の政府措置などの見出しを拾い、監視銘柄の名前と照合する
_have = {h["code"] for h in hits}
for q in ("PTS ストップ安", "PTS 急落", "夜間取引 急落 株価", "特別気配 売り気配"):
    for n in news(q) + []:
        for c, nm in STOCKS.items():
            if c in _have or not re.search(("(?<![A-Za-z])" + re.escape(nm) + "(?![A-Za-z])") if re.fullmatch(r"[A-Za-z&]+", nm) else re.escape(nm), n["title"]): continue  # SMCがTSMCに一致するのを防ぐ
            t = n["title"]
            # 株価ページ・掲示板などの定型の見出しは除く。下げを表す語が見出しに無ければ拾わない。24時間より古い記事も除く
            if re.search(r"株価・株式情報|株式情報|掲示板|チャート|株価 - |Yahoo!ファイナンス\s*$|株探|みんかぶ|kabutan|minkabu", t): continue
            if not re.search(r"ストップ安|急落|暴落|売り気配|特別売り気配|大幅安|急反落|続落|下落|安値", t): continue
            try:
                from email.utils import parsedate_to_datetime
                if (datetime.now(JST) - parsedate_to_datetime(n["date"])).total_seconds() > 86400: continue
            except Exception: continue
            hits.append({"code": c, "name": nm, "r": -98.0, "price": None, "prev": None, "note": "見出しで検知（PTS・特別気配など。値段は未確認）", "news": [n]}); _have.add(c)
hits.sort(key=lambda h: h["r"])
out = {"at": datetime.now(JST).isoformat(timespec="minutes"), "th": TH, "hits": hits}
try: old = {h["code"] for h in json.load(open("data/jumps.json"))["hits"]} if json.load(open("data/jumps.json"))["at"][:10] == out["at"][:10] else set()
except Exception: old = set()
json.dump(out, open("data/jumps.json", "w"), ensure_ascii=False, indent=1)
new = [h for h in hits if h["code"] not in old]
T = os.environ.get("NTFY_TOPIC")
if T and new:
    body = "\n".join(f"{h['name']}({h['code']}) " + (h.get("note") or f"{h['r']}% {h['price']:,}円") + (f"\n  {h['news'][0]['title']}" if h["news"] else "") for h in new)
    q = urllib.parse.urlencode({"title": "【個別株の急落】日経で説明できない下げ（ふだんの揺れの3倍以上）", "priority": "4", "click": "https://dai0093.github.io/kabu00931/signals.html"})
    ntfy_once.urlopen(urllib.request.Request(f"https://ntfy.sh/{T}?{q}", data=body.encode("utf-8"), method="POST"), timeout=30)
print(out["at"], [(h["name"], h["r"]) for h in hits])
try:
    print("JT", float(m["2914.T"].dropna().iloc[-1]), d["2914.T"].dropna().tail(3).to_dict())
except Exception as e: print("JT取得失敗", e)
