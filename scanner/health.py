"""データの健全性チェック：判定に使うデータが欠けていたり古いと、指摘される前に通知し、画面最上部に出す（data/health.json）。"""
import sys as _s,os as _o;_s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)));import ntfy_once
import json, os, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone, date
JST = timezone(timedelta(hours=9)); now = datetime.now(JST); P = []
def ld(f):
    try: return json.load(open(f, encoding="utf-8"))
    except Exception: return None
try:
    import jpholiday
    _hol = lambda d: jpholiday.is_holiday(d) or (d.month == 12 and d.day == 31) or (d.month == 1 and d.day <= 3)
except Exception:
    _hol = lambda d: False
def bd(d0):  # 東京の営業日ベースの経過日数（土日・祝日・年末年始を除く）
    d = datetime.strptime(d0, "%Y-%m-%d").date(); t = now.date(); n = 0
    while d < t:
        d += timedelta(days=1); n += (d.weekday() < 5 and not _hol(d))
    return n
D = ld("data/defense.json")
if not D: P.append("防御判定（defense.json）が読めない")
else:
    lag = bd(D["asOf"]) - (0 if now.hour >= 16 else 1)
    if lag >= 1: P.append(f"防御判定の日付が古い（{D['asOf']}）")
    # 2026-11-14修正：最新営業日の判定を残しているだけ（後の再計算でYahooが欠けた）なら問題にしない。古い日の判定を残している時だけ出す
    if "前回の判定を維持" in (D.get("note") or "") and lag >= 1: P.append(f"日経データ欠損で前回の判定（{D['asOf']}）を維持中")
    sx = list((D.get("dbg_sox") or {}).keys())
    if sx and bd(sx[-1]) - (0 if now.hour >= 7 else 1) >= 2: P.append(f"SOXが古い（{sx[-1]}）")
F = ld("data/finwatch.json")
if F:
    if F.get("stale_groups") and any(g in ("欧州銀", "米銀", "日本") for g in F["stale_groups"]): P.append("金融機関の主要な群が未更新：" + "、".join(F["stale_groups"]))
    c = F.get("credit") or {}
    if c.get("error") or not c: P.append("信用（社債ETF）が取れていない")
    try:
        if (now - datetime.fromisoformat(F["updatedAt"])).total_seconds() > 36 * 3600: P.append(f"金融機関の更新が止まっている（{F['updatedAt']}）")
    except Exception: pass
FI = ld("data/finwatch_intraday.json")
if FI and now.weekday() < 5 and 10 <= now.hour < 16:
    try:
        if (now - datetime.fromisoformat(FI["updatedAt"])).total_seconds() > 2.5 * 3600: P.append(f"取引時間中の途中判定が止まっている（最後 {FI['updatedAt'][5:16]}）")
    except Exception: pass
OP = ld("data/openlines.json")
if OP and now.weekday() < 5 and not _hol(now.date()) and (now.hour, now.minute) >= (9, 50) and now.hour < 15:
    if OP.get("date") != now.strftime("%Y-%m-%d"): P.append(f"下値の線が今日の分になっていない（{OP.get('date')}）")
    elif any("open" not in s for s in OP.get("stocks", [])) or len(OP.get("stocks", [])) < 7: P.append("下値の線：始値か線が取れていない銘柄がある")
BD = ld("data/bigdrop.json")
if BD and now.weekday() < 5 and not _hol(now.date()) and (now.hour, now.minute) >= (9, 50) and now.hour < 15 and BD.get("date") != now.strftime("%Y-%m-%d"):
    P.append("大幅安の確率が今日の分になっていない" + ("：" + "／".join(BD.get("errors") or []) if BD.get("errors") else ""))
H = {"at": now.isoformat(timespec="minutes"), "ok": not P, "problems": P}
old = ld("data/health.json") or {}
json.dump(H, open("data/health.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# 新しい問題が増えた時だけ通知（同じ内容を何度も送らない）
new = [p for p in P if p not in (old.get("problems") or [])]
T_ = os.environ.get("NTFY_TOPIC")
if T_ and new:
    q = urllib.parse.urlencode({"title": "【データ欠損】判定が不完全です", "priority": "4", "click": "https://dai0093.github.io/kabu00931/signals.html"})
    ntfy_once.urlopen(urllib.request.Request(f"https://ntfy.sh/{T_}?{q}", data="\n".join(new).encode("utf-8"), method="POST"), timeout=30)
print(H)
