"""CP4 · So có cặp trước và sau khi sửa, trên CÙNG manifest (Video L3, N20, N23)."""
from __future__ import annotations

from math import comb


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    """Bảng 2×2 theo case (pass^k). Chỉ xét case có ở cả hai bên.

    Khoá: both_pass, both_fail, fixed (trượt -> đạt), broken (đạt -> trượt).
    """
    table = {"both_pass": 0, "both_fail": 0, "fixed": 0, "broken": 0}
    for case_id in set(before) & set(after):
        b, a = bool(before[case_id]), bool(after[case_id])
        if b and a:
            table["both_pass"] += 1
        elif not b and not a:
            table["both_fail"] += 1
        elif not b and a:
            table["fixed"] += 1
        else:
            table["broken"] += 1
    return table


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    """p-value hai phía của kiểm định McNemar chính xác (nhị thức, p = 0,5). Không có cặp lệch -> 1.0."""
    n = fixed + broken
    if n == 0:
        return 1.0
    k = min(fixed, broken)
    tail = sum(comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    """Luật "không dời cột gôn": cả hai lần chạy dùng đúng manifest đã đóng băng."""
    norm = lambda s: (s or "").strip()
    return norm(sha_before) == norm(frozen_sha) and norm(sha_after) == norm(frozen_sha)


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    """before/after: kết quả summarize_runs. Trả bảng so sánh cho results/cp4_compare.json."""
    paired = paired_table(before["case_pass_hat_k"], after["case_pass_hat_k"])
    return {
        "same_manifest": same_manifest(sha_before, sha_after, frozen_sha),
        "paired": paired,
        "mcnemar_p": mcnemar_exact_p(paired["fixed"], paired["broken"]),
        "delta_pass_hat_k": round(after["pass_hat_k"] - before["pass_hat_k"], 4),
        "regressed_cases": sorted(c for c, ok in before["case_pass_hat_k"].items()
                                  if ok and not after["case_pass_hat_k"].get(c)),
        "before": {k: before[k] for k in ("pass_at_1", "pass_hat_k", "pass_hat_k_ci95",
                                          "cost_per_solved_vnd", "latency_p50_ms", "latency_p95_ms")},
        "after": {k: after[k] for k in ("pass_at_1", "pass_hat_k", "pass_hat_k_ci95",
                                        "cost_per_solved_vnd", "latency_p50_ms", "latency_p95_ms")},
    }
