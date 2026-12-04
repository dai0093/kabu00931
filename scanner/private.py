"""保有銘柄など個人の情報を、公開リポジトリに平文で置かないための暗号化。
- 保有銘柄はGitHubのSecret「HOLDINGS」（JSON：{"コード": ["銘柄名", 株数], ...}）から読む
- 結果は data/private.enc に AES-256-GCM で暗号化して保存（鍵はSecret「DASH_PASS」から PBKDF2 で生成）
- ダッシュボードはスマホ側でパスフレーズを入力して復号する（ブラウザ標準のWebCrypto）"""
import base64
import json
import os
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITER = 310_000


def _key(salt):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(os.environ["DASH_PASS"].encode())


USER = "data/holdings_user.enc"


def inbox_topic():
    """Toolの入力欄からの受け取り先（パスワードから作るので、パスワードを知る人だけが同じ名前を作れる）"""
    import hashlib
    return "kh" + hashlib.sha256(("kabu-hold-in:" + os.environ.get("DASH_PASS", "")).encode()).hexdigest()[:24]


def decrypt_file(path):
    raw = base64.b64decode(open(path).read().strip())
    return json.loads(AESGCM(_key(raw[:16])).decrypt(raw[16:28], raw[28:], None))


def sync_inbox():
    """ntfyに届いた暗号文（Toolの入力欄から）を受け取り、正しく復号できた最新のものを data/holdings_user.enc に保存"""
    import urllib.request
    if not os.environ.get("DASH_PASS"):
        return False
    try:
        x = urllib.request.urlopen(f"https://ntfy.sh/{inbox_topic()}/json?poll=1&since=12h", timeout=30).read().decode()
    except Exception as e:
        print("受け取り失敗", e); return False
    best = None
    for line in x.splitlines():
        try:
            m = json.loads(line)
            if m.get("event") != "message": continue
            raw = base64.b64decode(m["message"].strip())
            obj = json.loads(AESGCM(_key(raw[:16])).decrypt(raw[16:28], raw[28:], None))
            if isinstance(obj, dict) and isinstance(obj.get("holdings"), dict) and (best is None or obj.get("at", "") > best.get("at", "")):
                best = obj
        except Exception:
            continue
    if not best:
        return False
    try:
        cur = decrypt_file(USER)
        if cur.get("at", "") >= best.get("at", ""): return False
    except Exception:
        pass
    encrypt(best, USER); print("Toolから保有を受け取り", best.get("at"), len(best["holdings"]), "銘柄"); return True


def raw_holdings():
    """Toolで入力したもの（data/holdings_user.enc）があればそれを、無ければSecret「HOLDINGS」を使う"""
    try:
        h = decrypt_file(USER).get("holdings")
        if isinstance(h, dict): return h
    except Exception:
        pass
    raw = os.environ.get("HOLDINGS", "").strip()
    try:
        return json.loads(raw) if raw else {}
    except Exception as e:
        print("HOLDINGSの形式が不正", e); return {}


def holdings():
    try:
        return {str(k): (v[0], float(v[1])) for k, v in raw_holdings().items()}
    except Exception as e:
        print("HOLDINGSの形式が不正", e)
        return {}


def encrypt(obj, path="data/private.enc"):
    pw = os.environ.get("DASH_PASS", "")
    if not pw:
        print("DASH_PASS未設定のため個人データは保存しない")
        return False
    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())
    ct = AESGCM(key).encrypt(iv, json.dumps(obj, ensure_ascii=False).encode(), None)
    open(path, "w").write(base64.b64encode(salt + iv + ct).decode())
    return True
