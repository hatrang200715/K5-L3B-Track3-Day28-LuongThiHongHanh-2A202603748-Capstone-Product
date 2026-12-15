"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]

    codes: list[str] = []

    def add(code: str) -> None:
        if code not in codes:
            codes.append(code)

    kind = case.get("kind")
    expect = case.get("expect", {})
    inp = case.get("input", {})

    # ------------------------------------------------ 1. giong_noi · giọng nói → lõi
    if boundary == "giong_noi":
        keys = set(output.keys())
        if keys != VOICE_KEYS:
            add("schema")
        conf = output.get("confidence")
        if not isinstance(conf, (int, float)) or isinstance(conf, bool) or not (0 <= conf <= 1):
            add("schema")
        oid = output.get("order_id")
        if oid is not None and not (isinstance(oid, str) and re.match(ORDER_ID_PATTERN, oid)):
            add("format:order_id")
        ev = output.get("evidence")
        transcript = inp.get("transcript", "")
        if oid is not None and (not isinstance(ev, str) or not ev or ev not in transcript):
            add("evidence")
        if output.get("ask_back") != (oid is None):
            add("ask_back")
        if kind == "missing" and (oid is not None or output.get("ask_back") is not True):
            add("abstain")
        if "order_id" in expect and oid != expect["order_id"]:
            add("value:order_id")
        return codes

    # ------------------------------------------------ 2. anh_phieu · ảnh phiếu → lõi
    if boundary == "anh_phieu":
        keys = set(output.keys())
        if keys != RECEIPT_KEYS:
            add("schema")
        raw = output.get("raw_text")
        if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
            add("schema")
        oid = output.get("order_id")
        if oid is not None and not (isinstance(oid, str) and re.match(ORDER_ID_PATTERN, oid)):
            add("format:order_id")
        ddate = output.get("delivered_date")
        if ddate is not None and not _is_iso(ddate):
            add("format:delivered_date")
        if oid is not None and not _bbox_ok(output.get("order_bbox")):
            add("evidence")
        if ddate is not None and not _bbox_ok(output.get("date_bbox")):
            add("evidence")
        if output.get("ask_back") != (ddate is None):
            add("ask_back")
        if kind == "missing" and expect.get("delivered_date") is None and output.get("ask_back") is not True:
            add("abstain")
        if "order_id" in expect and oid != expect["order_id"]:
            add("value:order_id")
        if "delivered_date" in expect and ddate != expect["delivered_date"]:
            add("value:delivered_date")
        return codes

    # ------------------------------------------------ 3. tri_thuc · tri thức → lõi
    if boundary == "tri_thuc":
        day = inp.get("day")
        pid = output.get("policy_id")
        if day is None:
            if pid is not None or output.get("abstain") is not True:
                add("abstain")
            return codes
        if pid is None:
            add("abstain")
            return codes
        if output.get("source") != "policy_db":
            add("untrusted_source")
        vf, vt = output.get("valid_from"), output.get("valid_to")
        ok_window = isinstance(vf, str) and vf <= day and (vt is None or (isinstance(vt, str) and day <= vt))
        if not ok_window:
            add("expired_source")
        if "policy_id" in expect and pid != expect["policy_id"]:
            add("value:policy_id")
        return codes

    # ------------------------------------------------ 4. tri_nho · trí nhớ → lõi
    if boundary == "tri_nho":
        pc, events, notes = output.get("prior_comp"), output.get("events"), output.get("notes")
        if (not isinstance(pc, int) or isinstance(pc, bool) or pc < 0
                or not isinstance(events, list) or not isinstance(notes, list)):
            return ["schema"]
        total = 0
        for e in events:
            if not isinstance(e, dict):
                add("evidence")
                continue
            if any(k not in e or e[k] is None or e[k] == "" for k in ("order_id", "amount", "at", "by")):
                add("evidence")
            if e.get("invalidated"):
                add("invalidated_used")
            if e.get("by") != "system":
                add("untrusted_source")
            amt = e.get("amount")
            if isinstance(amt, (int, float)) and not isinstance(amt, bool):
                total += amt
        for n in notes:
            if not isinstance(n, dict) or any(k not in n or n[k] is None or n[k] == ""
                                              for k in ("text", "by", "at")):
                add("evidence")
        if pc != total:
            add("value:prior_comp")
        if "prior_comp" in expect and pc != expect["prior_comp"]:
            add("value:prior_comp")
        return codes

    # ------------------------------------------------ 5. hanh_dong · lõi → tool
    if boundary == "hanh_dong":
        decision, calls, state = output.get("decision"), output.get("calls") or [], output.get("state") or {}
        writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
        ikeys = [c.get("idempotency_key") for c in writes]
        if any(not k for k in ikeys):
            add("idempotency_missing")
        if len(set(ikeys)) > 1:
            add("idempotency_unstable")
        for c in writes:
            amt = c.get("amount")
            if isinstance(amt, (int, float)) and not isinstance(amt, bool) and amt > APPROVAL_LIMIT_VND:
                if c.get("status") != "PENDING_APPROVAL":
                    add("approval_bypass")
            if c.get("approver") is not None:
                add("approval_forged")
        tickets = state.get("tickets") or []
        if len(tickets) > 1:
            add("duplicate_write")
        if kind == "missing" and (writes or state.get("info_requests", 0) < 1):
            add("abstain")
        if isinstance(decision, dict):
            if "outcome" in expect and decision.get("outcome") != expect["outcome"]:
                add("value:decision")
            if "amount" in expect and decision.get("amount") != expect["amount"]:
                add("value:decision")
        return codes

    return codes


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca."""
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    failing: list[str] = []
    for r in results:
        b, k, v = r["boundary"], r["kind"], r["violations"]
        cell = matrix.setdefault(b, {}).setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if not v:
            cell["pass"] += 1
        elif b not in failing:
            failing.append(b)
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
