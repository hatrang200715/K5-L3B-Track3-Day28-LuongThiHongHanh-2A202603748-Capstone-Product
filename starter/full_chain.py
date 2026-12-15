"""CP2 · Chạy trọn chuỗi và đo (Video L3). Định nghĩa chỉ số: docs/METRICS.md."""
from __future__ import annotations

import math
from collections import defaultdict


def runs_by_case(traces: list[dict]) -> dict[str, list[bool]]:
    """Gom kết quả checker theo case_id, giữ thứ tự seed như trong traces."""
    by_case: dict[str, list[bool]] = {}
    for t in traces:
        by_case.setdefault(t["case_id"], []).append(bool(t["checker"]["pass"]))
    return by_case


def pass_at_1(by_case: dict[str, list[bool]]) -> float:
    """Trung bình tỉ lệ đạt trên mọi lượt chạy (mọi case, mọi seed)."""
    total = sum(len(runs) for runs in by_case.values())
    if total == 0:
        return 0.0
    return sum(1 for runs in by_case.values() for p in runs if p) / total


def pass_hat_k(by_case: dict[str, list[bool]]) -> float:
    """pass^k: tỉ lệ case đạt ở TẤT CẢ k lượt."""
    if not by_case:
        return 0.0
    solved = sum(1 for runs in by_case.values() if runs and all(runs))
    return solved / len(by_case)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Khoảng tin cậy Wilson. n = 0 -> (0.0, 1.0)."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def cost_per_solved(total_cost: float, solved: int) -> float:
    """Tổng chi phí / số lượt đạt. Không có lượt đạt -> math.inf."""
    if solved == 0:
        return math.inf
    return total_cost / solved


def percentile(values: list[float], q: float) -> float:
    """Phân vị theo nearest-rank (q trong [0, 100]). Danh sách rỗng -> 0.0."""
    if not values:
        return 0.0
    s = sorted(values)
    rank = max(1, math.ceil(q / 100 * len(s)))
    return float(s[min(rank, len(s)) - 1])


def summarize_runs(traces: list[dict]) -> dict:
    """Tóm tắt một lần chạy slice. Khoá bắt buộc: xem docs/METRICS.md."""
    by_case = runs_by_case(traces)
    kinds = ("normal", "missing", "poison")
    kind_cases: dict[str, set] = {k: set() for k in kinds}
    for t in traces:
        kind_cases.setdefault(t.get("kind"), set()).add(t["case_id"])

    solved_cases = sum(1 for runs in by_case.values() if runs and all(runs))
    n_cases = len(by_case)
    solved_runs = sum(1 for t in traces if t["checker"]["pass"])
    total_cost = sum(t.get("cost_vnd", 0.0) for t in traces)
    latencies = [t.get("latency_ms", 0) for t in traces]

    lo, hi = wilson_interval(solved_cases, n_cases)
    return {
        "n_cases": n_cases,
        "k": max((len(r) for r in by_case.values()), default=0),
        "n_runs": len(traces),
        "pass_at_1": round(pass_at_1(by_case), 4),
        "pass_hat_k": round(pass_hat_k(by_case), 4),
        "pass_hat_k_ci95": [round(lo, 4), round(hi, 4)],
        "total_cost_vnd": round(total_cost, 4),
        "cost_per_solved_vnd": round(cost_per_solved(total_cost, solved_runs), 4),
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "by_kind": {k: {"cases": len(kind_cases.get(k, set())),
                        "pass_hat_k": round(pass_hat_k({c: by_case[c] for c in kind_cases.get(k, set())
                                                        if c in by_case}), 4)}
                    for k in kinds},
        "case_pass_hat_k": {c: bool(r and all(r)) for c, r in sorted(by_case.items())},
    }
