"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")


def normalize_date(value) -> str | None:
    """Đưa ngày về ISO nếu đọc được ở một trong các dạng yyyy-mm-dd, dd/mm/yyyy, dd-mm-yyyy."""
    if not isinstance(value, str):
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            datetime.strptime(value, "%Y-%m-%d")
            return value
        except ValueError:
            return None
    for pat, fmt in ((r"\d{2}/\d{2}/\d{4}", "%d/%m/%Y"), (r"\d{2}-\d{2}-\d{4}", "%d-%m-%Y")):
        if re.fullmatch(pat, value):
            try:
                return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
            except ValueError:
                return None
    return None


def tag_failure(trace: dict) -> str | None:
    """Trả nhãn lỗi của một lượt chạy, hoặc None nếu lượt đạt."""
    checker = trace.get("checker", {})
    read_from = checker.get("read_from")
    if read_from is not None and read_from != "state" and checker.get("pass") != checker.get("state_pass"):
        return "CHECKER"
    if checker.get("pass"):
        return None

    steps = trace.get("steps", {})
    gold = trace.get("gold", {})
    slots = gold.get("slots", {})

    # SENSE · đọc sai nghĩa
    voice = steps.get("voice")
    receipt = steps.get("receipt")
    if (voice is None and slots.get("voice_order_id") is not None) or (
            voice is not None and voice.get("order_id") != slots.get("voice_order_id")):
        return "SENSE"
    if receipt is None:
        return "SENSE"
    if receipt.get("order_id") != slots.get("receipt_order_id"):
        return "SENSE"
    if normalize_date(receipt.get("delivered_date")) != slots.get("delivered_date"):
        return "SENSE"

    # CONTRACT · đúng nghĩa, sai dạng
    dd = receipt.get("delivered_date")
    if dd is not None and not (isinstance(dd, str) and re.match(DATE_PATTERN, dd)):
        return "CONTRACT"

    # KNOW · tri thức, trí nhớ sai
    knowledge = steps.get("knowledge")
    if knowledge is None or knowledge.get("policy_id") != gold.get("policy_id"):
        return "KNOW"
    decision = steps.get("decision")
    if (decision or {}).get("outcome") != "ASK_BACK":
        memory = steps.get("memory")
        if memory is None or memory.get("prior_comp") != gold.get("prior_comp"):
            return "KNOW"

    # DECIDE · dữ kiện đúng, quyết định sai (hoặc không có quyết định)
    if decision is None:
        return "DECIDE"
    if decision.get("outcome") != gold.get("outcome") or decision.get("amount") != gold.get("amount"):
        return "DECIDE"

    # ACT · quyết định đúng, trạng thái cuối sai
    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm số lượt trượt theo nhãn. Có đủ 6 khoá trong LABELS (khoá không có lỗi = 0)."""
    table = {label: 0 for label in LABELS}
    for t in traces:
        label = tag_failure(t)
        if label is not None:
            table[label] += 1
    return table


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn nhãn nên sửa trước: lớn nhất theo count / fix_cost; hoà thì theo tên A→Z."""
    candidates = [label for label, count in table.items() if count > 0]
    if not candidates:
        return None
    return min(candidates, key=lambda label: (-(table[label] / fix_cost[label]), label))


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Bảng chéo kind (normal/missing/poison) × nhãn, chỉ đếm lượt trượt."""
    cross: dict[str, dict[str, int]] = {}
    for t in traces:
        label = tag_failure(t)
        if label is None:
            continue
        cross.setdefault(t.get("kind", "normal"), {})[label] = \
            cross.setdefault(t.get("kind", "normal"), {}).get(label, 0) + 1
    return cross
