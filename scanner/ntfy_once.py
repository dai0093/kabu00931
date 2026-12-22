"""通知の送信口（全部の通知がここを通る）。同じ内容を同じ日に2回送らない。
2026-12-23：大幅安の警報が8:42に2回届いた。intraday-loop と openlines が同時に bigdrop.py を動かし、
「送ったか」の記録が各実行環境の中にしかなかったため。→ 送る前に GitHub に目印（タグ ntfy-日付-内容のハッシュ）を作る。
タグの作成は同じ名前では1回しか成功しないので、同時に何本走っても送るのは1本だけになる。
時刻（8:42 など）は比べる内容から外す。GitHub に届かない時は、取りこぼしを避けるため送る。"""
import hashlib,re,subprocess,urllib.parse,urllib.request,random
from datetime import datetime,timezone,timedelta
JST=timezone(timedelta(hours=9))
class _Skip:
    status=200
    def read(self): return b""
    def __enter__(self): return self
    def __exit__(self,*a): return False
def _claim(name):
    # 目印は実行ごとに別の中身（その場で作る空のコミット）を指す。既にある目印へは別の中身を押し込めないので、2本目以降は必ず拒否される
    # （同じ中身だと git は「変更なし」で成功扱いにする：検証200の4本目）
    import os,time
    env={**os.environ,"GIT_AUTHOR_NAME":"ntfy","GIT_AUTHOR_EMAIL":"noreply@example.com","GIT_COMMITTER_NAME":"ntfy","GIT_COMMITTER_EMAIL":"noreply@example.com"}
    try:
        sha=subprocess.run(["git","commit-tree","HEAD^{tree}","-m",f"{name} {os.getpid()} {time.time()}"],capture_output=True,text=True,timeout=30,env=env).stdout.strip()
        r=subprocess.run(["git","push","-q","origin",f"{sha or 'HEAD'}:refs/tags/{name}"],capture_output=True,text=True,timeout=60)
    except Exception as e: print("目印の作成に失敗（送る）",e); return True
    if r.returncode==0: return True
    if "already exists" in r.stderr or "rejected" in r.stderr: return False
    print("目印の作成に失敗（送る）",r.stderr.strip()[:200]); return True
def _cleanup(today):
    try:
        out=subprocess.run(["git","ls-remote","--tags","origin","ntfy-*"],capture_output=True,text=True,timeout=60).stdout
        old=[l.split("refs/tags/")[1] for l in out.splitlines() if "refs/tags/ntfy-" in l and l.split("refs/tags/ntfy-")[1][:8]<(today-timedelta(days=7)).strftime("%Y%m%d")]
        if old: subprocess.run(["git","push","-q","origin","--delete"]+old[:200],capture_output=True,timeout=120)
    except Exception: pass
def urlopen(req,timeout=30):
    if isinstance(req,str) or req.get_method()!="POST" or "ntfy.sh/" not in req.full_url: return urllib.request.urlopen(req,timeout=timeout)  # 受信（GET）はそのまま
    u=req.full_url
    p=urllib.parse.urlparse(u);q=urllib.parse.parse_qs(p.query);body=(req.data or b"").decode("utf-8","ignore")
    text=re.sub(r"\d{1,2}:\d{2}","",p.path+"|"+"".join(q.get("title",[]))+"|"+body)
    today=datetime.now(JST).date();h=hashlib.sha1(text.encode()).hexdigest()[:12]
    if not _claim(f"ntfy-{today.strftime('%Y%m%d')}-{h}"):
        print("同じ通知を今日すでに送ったため送らない：","".join(q.get("title",[]))); return _Skip()
    if random.random()<0.05: _cleanup(today)
    return urllib.request.urlopen(req,timeout=timeout)
