# 検証200：通知の送信口。2本を同時に走らせて、目印を取れるのが1本だけか（実際の通知は送らない）
import sys,subprocess,threading;sys.path.insert(0,"scanner");import ntfy_once
n="ntfy-test-dup-"+__import__("datetime").datetime.now().strftime("%H%M%S");R=[]
def w(): R.append(ntfy_once._claim(n))
T=[threading.Thread(target=w) for _ in range(3)];[t.start() for t in T];[t.join() for t in T]
print("同時3本の結果:",R,"→ 取れたのは",sum(R),"本")
print("4本目（後から）:",ntfy_once._claim(n));print("5本目（後から）:",ntfy_once._claim(n))
subprocess.run(["git","push","-q","origin","--delete",n]);print("後片付け済み")
