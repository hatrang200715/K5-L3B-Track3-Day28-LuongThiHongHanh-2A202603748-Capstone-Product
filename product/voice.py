"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}   # từ đệm hay gặp — "không" KHÔNG nằm ở đây: nó là chữ số 0
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md)."""
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    low = transcript.lower()
    cands: list[tuple[int, str, str, float]] = []
    for m in _WRITTEN.finditer(low):
        # evidence phải là chuỗi con của transcript GỐC (lower() giữ độ dài nên vị trí khớp)
        cands.append((m.start(), f"DH-{m.group(2)}", transcript[m.start():m.end()], 0.95))
    pos = low.find("đê hát")
    while pos >= 0:
        start = pos + len("đê hát")
        tokens = re.findall(r"[^\s,.!?]+", low[start:])
        digits: list[str] = []
        cur = start
        for tok in tokens:
            idx = low.find(tok, cur)
            if tok in FILLERS:                 # bỏ từ đệm
                cur = idx + len(tok)
                continue
            if tok in WORD2DIGIT:
                digits.append(WORD2DIGIT[tok])
                cur = idx + len(tok)
            else:
                break
            if len(digits) == 3:
                break
        # Chỉ nhận mã khi ĐỦ 3 chữ số; thiếu thì coi như không đọc được → ask_back.
        if len(digits) == 3:
            cands.append((pos, "DH-" + "".join(digits), transcript[pos:cur], 0.8))
        pos = low.find("đê hát", start)
    # Khách nói nhầm rồi tự sửa trong cùng cuộc gọi: mã nhắc SAU CÙNG là mã khách muốn nói.
    if cands:
        _, oid, ev, conf = max(cands, key=lambda c: c[0])
        out.update(order_id=oid, confidence=conf, evidence=ev, ask_back=False)
    return out
