"""振幅の定理（2026-12-11）：転換点（山・谷）を機械的に決め、振幅の比で次の山・谷を予測して採点する。
転換点：ジグザグ法。直近の高値（安値）から θ＝0.15（対数、約14%）逆に動いたら、その高値（安値）を山（谷）と確定する。θは調整しない（後から合わせない）。
振幅：A＝ln(終点÷始点)。
定理1（破断）：下げ D＝ln(山0÷谷1)、直前の上げ U0＝ln(山0÷谷0)、r＝D÷U0。r＞1 なら次の山は山0を超えない。
定理2（深い破断の戻り）：r≥1.7 なら、戻り ρ＝ln(山2÷谷1)÷D は 0.50 以下（山2 ≤ 谷1×e^(0.50×D)）。
定理3（押し）：破断後の最初の戻り U1＝ln(山2÷谷1) に対し、押し k＝ln(山2÷谷3)÷U1 は
  3a：0.65 以下で止まる（谷3 ≥ 山2×e^(−0.65×U1)）
  3b：0.49〜0.57 に収まる（狭い帯）
  対象：θ÷U1 ≤ 0.49 のときだけ（戻りが小さいと、山の確定に必要な θ の下げだけで k が帯を超え、予測の前に結果が決まってしまうため）
定理4（2回目の戻り）：谷3 から戻った山4 は 山2 を超えない。
採点：予測は条件がそろった日（転換点が確定した日）に固定し、その後の値動きだけで決まる。失敗の価格に触れた時点で外れ、次の転換点が確定した時点で的中。
信頼度＝(的中＋1)÷(件数＋2)（件数が少ないうちは50%に寄せる）。"""
import math
TH = 0.15
CLAIMS = {
    "T1": "定理1 破断のあと次の山は前の山を超えない",
    "T2": "定理2 深い破断(r≥1.7)の戻りは下げ幅の0.50以下",
    "T3a": "定理3a 戻りのあとの押しは戻り幅の0.65以内で止まる",
    "T3b": "定理3b 押しは戻り幅の0.49〜0.57で止まる",
    "T4": "定理4 2回目の戻りは1回目の戻りの山を超えない",
}


def zigzag(rows, th=TH):
    """rows: [(date, high, low, close)] → 転換点 [{"d","p","t":"H"/"L","cd"(確定日)}]、進行中の端 ext"""
    piv = []
    if not rows: return piv, None
    d0, h0, l0, _ = rows[0]
    hi, hd, lo, ld_ = h0, d0, l0, d0
    trend = 0  # 0 未定, 1 上げ中(山を探す), -1 下げ中(谷を探す)
    for d, h, l, c in rows[1:]:
        if trend >= 0 and h > hi: hi, hd = h, d
        if trend <= 0 and l < lo: lo, ld_ = l, d
        if trend == 0:
            if math.log(hi / lo) >= th:
                if hd > ld_: piv.append({"d": ld_, "p": lo, "t": "L", "cd": d}); trend = 1; lo, ld_ = l, d
                else: piv.append({"d": hd, "p": hi, "t": "H", "cd": d}); trend = -1; hi, hd = h, d
            continue
        if trend == 1:
            if math.log(hi / l) >= th:
                piv.append({"d": hd, "p": hi, "t": "H", "cd": d}); trend = -1; lo, ld_ = l, d
        else:
            if math.log(h / lo) >= th:
                piv.append({"d": ld_, "p": lo, "t": "L", "cd": d}); trend = 1; hi, hd = h, d
    ext = {"t": "H", "p": hi, "d": hd} if trend == 1 else {"t": "L", "p": lo, "d": ld_} if trend == -1 else None
    return piv, ext


def predictions(piv):
    """転換点の列から、各定理の予測（固定日・失敗の価格・判定に使う転換点の番号）を作る"""
    out = []
    for i in range(2, len(piv)):
        a, b, c = piv[i - 2], piv[i - 1], piv[i]
        # i が谷：a=谷0, b=山0, c=谷1
        if c["t"] == "L" and b["t"] == "H":
            U0 = math.log(b["p"] / a["p"]); D = math.log(b["p"] / c["p"]); r = D / U0
            if r > 1:
                base = {"i": i, "fix": c["cd"], "r": round(r, 3), "D": round(D, 4)}
                out.append({**base, "k": "T1", "side": "up", "fail": b["p"], "lvl": round(b["p"], 1), "note": f"r＝{D:.3f}÷{U0:.3f}＝{r:.2f}"})
                if r >= 1.7:
                    lim = c["p"] * math.exp(0.5 * D)
                    out.append({**base, "k": "T2", "side": "up", "fail": lim, "lvl": round(lim, 1), "note": f"{c['p']:,.0f}×e^(0.50×{D:.3f})＝{lim:,.0f}"})
        # i が山で、その前が破断（i-1=谷1, i-2=山0, i-3=谷0）
        if c["t"] == "H" and i >= 3 and is_break(piv, i - 1) and TH / math.log(c["p"] / b["p"]) <= 0.49:
            U1 = math.log(c["p"] / b["p"]); f65 = c["p"] * math.exp(-0.65 * U1)
            base = {"i": i, "fix": c["cd"], "U1": round(U1, 4)}
            out.append({**base, "k": "T3a", "side": "down", "fail": f65, "lvl": round(f65, 1), "note": f"{c['p']:,.0f}×e^(−0.65×{U1:.4f})＝{f65:,.0f}"})
            lo57, hi49 = c["p"] * math.exp(-0.57 * U1), c["p"] * math.exp(-0.49 * U1)
            out.append({**base, "k": "T3b", "side": "band", "fail": lo57, "top": hi49, "lvl": round(lo57, 1), "note": f"{hi49:,.0f}〜{lo57:,.0f}"})
        # i が谷で、i-1 が T3 の山（i-2=谷1 が破断）
        if c["t"] == "L" and i >= 4 and is_break(piv, i - 2):
            out.append({"i": i, "fix": c["cd"], "k": "T4", "side": "up", "fail": b["p"], "lvl": round(b["p"], 1), "note": f"{b['p']:,.0f}円を超えない"})
    return out


def is_break(piv, j):
    """j番目（谷）が r＞1 の破断か"""
    if j < 2 or piv[j]["t"] != "L": return False
    a, b, c = piv[j - 2], piv[j - 1], piv[j]
    return math.log(b["p"] / c["p"]) > math.log(b["p"] / a["p"])


def judge(p, piv, rows):
    """予測の結果。'hit' / 'miss' / None（未確定）と確定日"""
    nxt = p["i"] + 1  # 判定に使う次の転換点
    after = [r for r in rows if r[0] > p["fix"]]
    end = piv[nxt]["cd"] if nxt < len(piv) else None
    for d, h, l, c in after:
        if end and d > end: break
        if p["side"] == "up" and h > p["fail"]: return "miss", d
        if p["side"] == "down" and l < p["fail"]: return "miss", d
        if p["side"] == "band" and l < p["fail"]: return "miss", d
    if end is None: return None, None
    if p["side"] == "band":
        v = piv[nxt]["p"]
        return ("hit" if p["fail"] <= v <= p["top"] else "miss"), end
    return "hit", end


def laplace(s, n):
    return (s + 1) / (n + 2)
