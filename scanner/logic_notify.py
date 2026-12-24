"""ロジックツリー通知：data/logic_tree.json（市場リスクダッシュボードの定時更新が書き込む）を
前回版と比べ、重要な状態変化だけをntfyへ送る。仕様書10章：
- 通知する：フェーズ変化、枝の状態変化（点灯／接近／未点灯）、新しい事象（実行済み・接近・緩和・訂正）
- 通知しない：既知情報の再掲、価格更新だけ
- 同じ事象・同じ状態は重複させない（事象は 日付|見出し|状態 で識別）"""
import sys as _s,os as _o;_s.path.insert(0,_o.path.dirname(_o.path.abspath(__file__)));import ntfy_once
import json
import os
import subprocess
import urllib.parse
import urllib.request

TOPIC = os.environ.get("NTFY_TOPIC", "")
LINK = "https://dai0093.github.io/kabu00931/signals.html#logic"
LAB = {"lit": "点灯", "near": "接近", "ok": "未点灯", "na": "未取得", "stale": "期限切れ"}

cur = json.load(open("data/logic_tree.json", encoding="utf-8"))
try:
    prev = json.loads(subprocess.run(["git", "show", "HEAD~1:data/logic_tree.json"],
                                     capture_output=True, text=True, check=True).stdout)
except Exception:
    prev = {}

lines = []
# 2026-12-16：検証47で予測出来たのは2008型だけ。フェーズ・他の経路・事象の通知はやめ、2008型の項目の変化だけ送る
P08 = {'私募信用', 'HY OAS', '金融機関株価', '生保', 'NFCI', 'VIX'}

def states(d):
    return {f"{ly}:{it[0]}": it[1] for ly, items in (d.get("layers") or {}).items() for it in items}  # 2026-11-07：3要素（注記付き）にも対応
p, c = states(prev), states(cur)
for k, s in c.items():
    if k.split(':')[1] in P08 and p.get(k) != s and s != "na":
        lines.append(f"{k.split(':')[1]}：{LAB.get(p.get(k), '—')} → {LAB.get(s, s)}")

key = lambda e: f"{e.get('date')}|{e.get('title')}|{e.get('state')}"
seen = {key(e) for e in prev.get("events", [])}
new_ev = [e for e in cur.get("events", []) if key(e) not in seen
          and e.get("state") in ("実行済み", "接近", "緩和", "訂正")]
for e in []:  # 事象の通知は廃止（未検証）
    lines.append(f"【{e['state']}】{e['date']} {e['title']}\n影響：{e.get('impact', '')[:80]}\n出典：{e.get('source', '')}")

log = {"checked": cur.get("updatedAt"), "sent": False, "items": len(lines)}
if lines and TOPIC:
    title = "2008型（信用の伝播）の項目が変化"
    body = "\n\n".join(lines[:8])
    q = urllib.parse.urlencode({"title": title, "click": LINK})
    for k in range(3):
        try:
            ntfy_once.urlopen(urllib.request.Request(f"https://ntfy.sh/{TOPIC}?{q}",
                                   data=body.encode("utf-8"), method="POST"), timeout=30)
            log["sent"] = True; break
        except Exception as e:
            log["error"] = str(e)
    print(title); print(body)
else:
    print("通知なし（重要な変化なし）")
json.dump(log, open("data/logic_notify_log.json", "w", encoding="utf-8"), ensure_ascii=False)
